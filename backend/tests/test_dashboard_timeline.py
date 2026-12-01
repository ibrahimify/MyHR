"""Timeline boundaries and tenant isolation without relying on database RLS."""
from datetime import datetime

from app.context import OrganizationContext, get_organization_context
from src.database.models import PromotionHistory, SalaryIncrementHistory
from tests.test_employees import api, employee_payload


def test_timeline_counts_and_foreign_relationships(api, monkeypatch):
    client, factory = api
    monkeypatch.setattr("src.services.dashboard_timeline.utc_now", lambda: datetime(2024, 3, 1, 12))
    own = client.post("/api/employees", json=employee_payload(join_date="2024-02-01")).json()["id"]
    client.post("/api/employees", json=employee_payload(first_name="Inactive", status="inactive"))
    with factory() as session:
        for org, employee, title, actor in ((1, own, 1, 1), (2, 20, 2, 2), (1, 20, 1, 1)):
            session.add(PromotionHistory(organization_id=org, employee_id=employee, from_title_id=title,
                to_title_id=title, approved_by_id=actor, basis="time_based", promoted_at=datetime(2024, 2, 29)))
            session.add(SalaryIncrementHistory(organization_id=org, employee_id=employee, approved_by_id=actor,
                salary_before=1, salary_after=2, increment_type="fixed", increment_value=1,
                applied_at=datetime(2024, 2, 29)))
        session.commit()
    result = client.get("/api/dashboard/timeline?period=ytd")
    assert result.status_code == 200
    assert result.headers["cache-control"] == "no-store"
    buckets = result.json()["buckets"]
    assert [row["start"] for row in buckets] == ["2024-01-01", "2024-02-01", "2024-03-01"]
    assert [row["headcount"] for row in buckets] == [0, 1, 1]
    assert [row["promotions"] for row in buckets] == [0, 1, 0]
    assert [row["increments"] for row in buckets] == [0, 1, 0]
    assert client.get("/api/dashboard/timeline?period=bogus").status_code == 422
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, "hr_officer")
    assert client.get("/api/dashboard/timeline?period=week").status_code == 200
    week = client.get("/api/dashboard/timeline?period=week").json()["buckets"]
    month = client.get("/api/dashboard/timeline?period=month").json()["buckets"]
    year = client.get("/api/dashboard/timeline?period=year").json()["buckets"]
    assert [row["start"] for row in week] == ["2024-02-24", "2024-02-25", "2024-02-26", "2024-02-27", "2024-02-28", "2024-02-29", "2024-03-01"]
    assert [row["start"] for row in month] == ["2024-02-03", "2024-02-10", "2024-02-17", "2024-02-24"]
    assert len(year) == 12 and year[0]["start"] == "2023-04-01" and year[-1]["start"] == "2024-03-01"
