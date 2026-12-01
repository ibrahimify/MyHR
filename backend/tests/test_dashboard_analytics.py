"""Dashboard analytics remain tenant scoped without relying on hosted RLS."""
from datetime import datetime

from app.context import OrganizationContext, get_organization_context
from src.database.models import Employee, OrgUnit, PromotionHistory
from tests.test_employees import api, employee_payload


def test_promotion_trend_periods_custom_validation_and_foreign_relationships(api, monkeypatch):
    client, factory = api
    monkeypatch.setattr("src.services.dashboard_analytics.utc_now", lambda: datetime(2024, 3, 1, 12))
    own = client.post("/api/employees", json=employee_payload()).json()["id"]
    with factory() as session:
        for org, employee, from_title, actor, when in (
            (1, own, 1, 1, datetime(2024, 2, 29, 23)),
            (1, own, 1, 1, datetime(2024, 3, 1, 12)),
            (1, own, 1, 1, datetime(2024, 3, 1, 13)),
            (2, 20, 2, 2, datetime(2024, 2, 29)),
            (1, 20, 1, 1, datetime(2024, 2, 29)),
            (1, own, 2, 1, datetime(2024, 2, 29)),
            (1, own, 1, 2, datetime(2024, 2, 29)),
        ):
            session.add(PromotionHistory(organization_id=org, employee_id=employee,
                from_title_id=from_title, to_title_id=1 if org == 1 else 2,
                approved_by_id=actor, basis="time_based", promoted_at=when))
        session.commit()
    for period in ("week", "month", "year", "ytd"):
        response = client.get(f"/api/dashboard/promotion-trend?period={period}")
        assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
        assert sum(bucket["count"] for bucket in response.json()["buckets"]) == 2
    custom = client.get("/api/dashboard/promotion-trend?period=custom&start=2024-02-29&end=2024-03-01")
    assert [row["count"] for row in custom.json()["buckets"]] == [1, 2]
    for query in ("period=custom", "period=custom&start=2024-03-02&end=2024-03-01",
                  "period=custom&start=2023-01-01&end=2024-12-31", "period=week&start=2024-01-01",
                  "period=custom&start=2024-02-30&end=2024-03-01", "period=custom&start=1700000000&end=2024-03-01"):
        assert client.get('/api/dashboard/promotion-trend?' + query).status_code == 422
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, "hr_officer")
    assert client.get('/api/dashboard/promotion-trend').status_code == 200


def test_distribution_walks_own_hierarchy_and_never_exposes_foreign_names(api):
    client, factory = api
    with factory() as session:
        session.add_all([
            OrgUnit(id=3, organization_id=1, name='Division A', unit_type='division'),
            OrgUnit(id=4, organization_id=1, name='Department A', unit_type='department', parent_id=3),
            OrgUnit(id=5, organization_id=1, name='Team A', unit_type='team', parent_id=4),
            OrgUnit(id=6, organization_id=1, name='Orphan', unit_type='unit', parent_id=2),
        ])
        session.commit()
    for unit_id, status in ((5, 'active'), (5, 'active'), (6, 'active'), (5, 'inactive')):
        result = client.post('/api/employees', json=employee_payload(org_unit_id=unit_id, status=status))
        assert result.status_code == 201
    with factory() as session:
        # A corrupt own employee pointing directly at a foreign unit must not leak its name.
        employee = session.query(Employee).filter_by(organization_id=1, org_unit_id=5).first()
        employee.org_unit_id = 2
        session.commit()
    response = client.get('/api/dashboard/organization-distribution?level=division')
    assert response.status_code == 200 and response.headers['cache-control'] == 'no-store'
    items = response.json()['items']
    assert {row['name']: row['count'] for row in items} == {'Division A': 1, 'Orphan': 1, 'Unassigned': 1}
    assert 'Foreign Unit' not in response.text
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, 'hr_officer')
    assert client.get('/api/dashboard/organization-distribution?level=team').status_code == 200
    assert client.get('/api/dashboard/organization-distribution?level=invalid').status_code == 422


def test_distribution_groups_small_categories_after_thirteen(api):
    client, factory = api
    with factory() as session:
        for index in range(15):
            unit = OrgUnit(organization_id=1, name=f'Department {index:02}', unit_type='department')
            session.add(unit)
            session.flush()
            session.add(Employee(organization_id=1, employee_id=f'GROUP-{index}', first_name='Synthetic',
                last_name='Grouping', degree='BSc', position='Test', join_date=datetime(2024, 1, 1),
                base_salary=1, status='active', title_id=1, org_unit_id=unit.id))
        session.commit()
    items = client.get('/api/dashboard/organization-distribution?level=department').json()['items']
    assert len(items) == 14 and items[-1] == {'name': 'All other departments', 'count': 2}
    assert sum(item['count'] for item in items) == 15
