from app.context import OrganizationContext, get_organization_context
from src.database.models import Employee
from tests.test_employees import api, employee_payload

def test_reporting_graph_exposes_work_identity_only_and_filters_foreign_relationships(api):
    client, factory = api
    employee_id = client.post("/api/employees", json=employee_payload()).json()["id"]
    with factory() as session:
        employee = session.get(Employee, employee_id)
        employee.org_unit_id = 2
        employee.reports_to_id = 20
        session.commit()
    for role in ("admin", "hr_officer"):
        client.app.dependency_overrides[get_organization_context] = lambda role=role: OrganizationContext(1, 1, role)
        response = client.get("/api/org-units/people")
        assert response.status_code == 200 and response.headers["cache-control"] == "private, no-store"
        assert len(response.json()["items"]) == 1
        item = response.json()["items"][0]
        assert set(item) == {"id", "name", "position", "org_unit_id", "reports_to_id"}
        assert item["id"] == employee_id and item["org_unit_id"] is None and item["reports_to_id"] is None
