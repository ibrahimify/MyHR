"""Complete progression paging, stable ordering and corrupted-reference isolation."""
from datetime import datetime

from tests.test_employees import api, employee_payload
from src.database.models import Employee, PromotionHistory, SalaryIncrementHistory


def test_complete_history_is_searchable_and_stably_paginated(api):
    client, factory = api
    eid = client.post("/api/employees", json=employee_payload()).json()["id"]
    when = datetime(2026, 1, 1)
    with factory() as session:
        for index in range(125):
            session.add(SalaryIncrementHistory(organization_id=1, employee_id=eid,
                salary_before=2000 + index, salary_after=2100 + index,
                increment_type="fixed", increment_value=100, approved_by_id=1,
                applied_at=when, notes=f"Synthetic event {index:03d}"))
        session.add(PromotionHistory(organization_id=1, employee_id=eid,
            from_title_id=1, to_title_id=1, approved_by_id=1, basis="admin_override",
            promoted_at=when, notes="Synthetic promotion"))
        session.commit()
    seen = []
    for page in range(1, 7):
        response = client.get(f"/api/progression/history?page={page}&page_size=25")
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["total"] == 126 and data["page"] == page
        seen += [(row["kind"], row["id"]) for row in data["items"]]
        assert all(row["approved_by"] and row["employee_id"] == eid for row in data["items"])
    assert len(seen) == len(set(seen)) == 126
    assert seen[:25] == [(row["kind"], row["id"]) for row in client.get("/api/progression/history").json()["items"]]
    match = client.get("/api/progression/history?search=Synthetic%20event%20000").json()
    assert match["total"] == 1 and match["items"][0]["notes"] == "Synthetic event 000"
    assert client.get("/api/progression/history?page=999").json()["items"] == []
    for query in ("page=0", "page_size=101", "search=" + "x" * 101):
        assert client.get("/api/progression/history?" + query).status_code == 422


def test_history_never_exposes_foreign_employee_title_or_approver(api):
    client, factory = api
    eid = client.post("/api/employees", json=employee_payload()).json()["id"]
    with factory() as session:
        foreign = session.get(Employee, 20)
        session.add_all([
            PromotionHistory(organization_id=1, employee_id=eid, from_title_id=foreign.title_id,
                to_title_id=foreign.title_id, approved_by_id=2, basis="admin_override"),
            PromotionHistory(organization_id=1, employee_id=20, from_title_id=1,
                to_title_id=1, approved_by_id=1, basis="admin_override", notes="Corrupt foreign employee"),
            PromotionHistory(organization_id=2, employee_id=eid, from_title_id=1,
                to_title_id=1, approved_by_id=2, basis="admin_override", notes="Foreign history"),
        ])
        session.commit()
    data = client.get("/api/progression/history").json()
    assert data["total"] == 1
    row = data["items"][0]
    assert row["from_title"] is None and row["to_title"] is None and row["approved_by"] is None
    assert row["detail"] == "Unavailable title"
    assert client.get("/api/progression/history?search=Foreign").json()["total"] == 0
