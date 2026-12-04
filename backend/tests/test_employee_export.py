import csv
import json
from io import StringIO
import pytest
from app.context import OrganizationContext, get_organization_context
from tests.test_employees import api, employee_payload
from src.database.models import AuditLog, Employee

@pytest.mark.parametrize("language", ["en", "hu", "ar"])
def test_directory_export_is_admin_only_tenant_scoped_and_formula_safe(api, language):
    client, factory = api
    employee = client.post("/api/employees", json=employee_payload(first_name="=1+1")).json()
    assert "id" in employee
    with factory() as session:
        session.get(Employee, employee["id"]).base_salary = 0
        session.commit()
    response = client.get(f"/api/employees/export.csv?language={language}")
    assert response.status_code == 200 and response.headers["cache-control"] == "private, no-store"
    rows = list(csv.reader(StringIO(response.content.decode("utf-8-sig"))))
    assert len(rows) == 2 and len(rows[0]) == 11
    assert rows[1][0] == employee["employee_id"] and rows[1][1].startswith("'=1+1")
    assert rows[1][6] == "0.0" and "Other Tenant" not in response.text
    with factory() as session:
        event = session.query(AuditLog).filter_by(organization_id=1, action="settings.export_employees").one()
        assert json.loads(event.after_value) == {"rows": 1, "language": language}
        assert "=1+1" not in event.after_value
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, "hr_officer")
    assert client.get(f"/api/employees/export.csv?language={language}").status_code == 403
