"""Employee API tenant isolation and mutation tests."""

from collections.abc import Iterator
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.context import (
    OrganizationContext,
    get_authorized_session,
    get_organization_context,
)
from app.main import create_app
from src.database.models import (
    AuditLog, Base, Employee, Organization, OrgUnit, PromotionRule, ReferenceCounter, SystemUser, Title
)
from src.services.employee_service import list_employees
from src.database.models import PerformanceScore
from src.database.models import Commendation, CommendationEmployee, Sanction, PromotionHistory


@pytest.fixture()
def api() -> Iterator[tuple[TestClient, sessionmaker]]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    with session_factory() as session:
        session.add_all([
            Organization(id=1, name="First Organization", slug="first"),
            Organization(id=2, name="Second Organization", slug="second"),
            Title(
                id=1,
                organization_id=1,
                name="L7",
                label="Entry Level",
                degree_requirement="BSc",
                base_salary_min=2000,
                base_salary_max=3000,
            ),
            OrgUnit(id=1, organization_id=1, name="Engineering", unit_type="department"),
            OrgUnit(id=2, organization_id=2, name="Foreign Unit", unit_type="department"),
            Title(
                id=2,
                organization_id=2,
                name="L7",
                label="Entry Level",
                degree_requirement="BSc",
                base_salary_min=2000,
                base_salary_max=3000,
            ),
            SystemUser(
                id=1,
                organization_id=1,
                username="local-admin",
                password_hash="not-used-by-api-tests",
                role="admin",
                full_name="Local Administrator",
            ),
            SystemUser(
                id=2,
                organization_id=2,
                username="foreign-admin",
                password_hash="not-used-by-api-tests",
                role="admin",
                full_name="Foreign Administrator",
            ),
            Employee(
                id=20,
                organization_id=2,
                employee_id="EMP-0001",
                first_name="Other",
                last_name="Tenant",
                degree="BSc",
                position="Analyst",
                join_date=datetime(2024, 1, 1),
                base_salary=2500,
                status="active",
                title_id=2,
            ),
        ])
        session.commit()

    app = create_app()

    def session_override():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_authorized_session] = session_override
    app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, "admin")
    with TestClient(app) as client:
        yield client, session_factory
    Base.metadata.drop_all(engine)
    engine.dispose()


def employee_payload(**overrides):
    payload = {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "degree": "BSc",
        "position": "Software Engineer",
        "join_date": "2024-02-01",
        "base_salary": 2600,
        "status": "active",
        "title_id": 1,
    }
    payload.update(overrides)
    return payload


def review_payload(**overrides):
    return dict(score=80, max_score=100, evaluation_date="2026-12-02",
                review_type="annual", review_period="2026", notes="Reviewed evidence", **overrides)


def test_performance_weighted_history_correction_and_atomic_audit(api):
    client, factory = api
    employee_id = client.post("/api/employees", json=employee_payload()).json()["id"]
    url = f"/api/employees/{employee_id}/performance"
    result = client.post(url, json=review_payload(goal_score=90, competency_score=80, conduct_score=70, teamwork_score=60))
    assert result.status_code == 201, result.text
    review = result.json()
    assert review["score"] == 80
    assert "evaluator_id" not in review
    duplicate = client.post(url, json=review_payload())
    assert duplicate.status_code == 409
    updated = client.put(f"{url}/{review['id']}", json={**review_payload(), "score": 95})
    assert updated.status_code == 200, updated.text
    assert updated.json()["percentage"] == 95
    assert client.get(url).json() == {"total": 1, "items": [updated.json()]}
    with factory() as session:
        row = session.query(PerformanceScore).one()
        assert row.organization_id == 1 and row.evaluator_id == 1
        logs = session.query(AuditLog).filter_by(target_table="performance_score").all()
        assert [log.action for log in logs] == ["performance_review.record", "performance_review.update"]
        import json
        assert json.loads(logs[1].before_value)["score"] == 80
        assert json.loads(logs[1].after_value)["score"] == 95


def test_performance_foreign_employee_review_and_actor_are_denied(api):
    client, factory = api
    own_id = client.post("/api/employees", json=employee_payload()).json()["id"]
    with factory() as session:
        session.add(PerformanceScore(id=50, organization_id=2, employee_id=20, evaluator_id=2,
            score=10, max_score=100, review_type="annual", review_period="2026"))
        session.commit()
    assert client.get("/api/employees/20/performance").status_code == 404
    assert client.post("/api/employees/20/performance", json=review_payload()).status_code == 404
    assert client.put(f"/api/employees/{own_id}/performance/50", json=review_payload()).status_code == 404
    assert client.get(f"/api/employees/{own_id}/performance").json() == {"total": 0, "items": []}
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 2, "admin")
    assert client.post(f"/api/employees/{own_id}/performance", json=review_payload()).status_code == 403
    with factory() as session:
        assert session.query(PerformanceScore).count() == 1
        assert session.query(AuditLog).filter_by(target_table="performance_score").count() == 0


@pytest.mark.parametrize("patch", [
    {"score": 101}, {"max_score": 0}, {"goal_score": 50}, {"score": "NaN"},
    {"review_period": "  "}, {"evaluator_id": 2}, {"organization_id": 2},
    {"goal_score": 101, "competency_score": 80, "conduct_score": 70, "teamwork_score": 60},
])
def test_performance_invalid_input_never_writes(api, patch):
    client, factory = api
    employee_id = client.post("/api/employees", json=employee_payload()).json()["id"]
    assert client.post(f"/api/employees/{employee_id}/performance", json={**review_payload(), **patch}).status_code == 422
    with factory() as session:
        assert session.query(PerformanceScore).count() == 0


def test_performance_legacy_history_is_paginated_and_hr_can_review(api):
    client, factory = api
    employee_id = client.post("/api/employees", json=employee_payload()).json()["id"]
    with factory() as session:
        session.add_all([PerformanceScore(organization_id=1, employee_id=employee_id, evaluator_id=1,
            score=75, max_score=100, review_type="legacy", review_period=None, goal_score=70)
            for _ in range(3)])
        session.add(SystemUser(id=3, organization_id=1, username="reviewer", role="hr_officer",
            password_hash="not-used", full_name="Synthetic Reviewer"))
        session.commit()
    url = f"/api/employees/{employee_id}/performance"
    first = client.get(url, params={"page_size": 2}).json()
    second = client.get(url, params={"page_size": 2, "page": 2}).json()
    assert first["total"] == second["total"] == 3
    assert len(first["items"]) == 2 and len(second["items"]) == 1
    assert not ({row["id"] for row in first["items"]} & {row["id"] for row in second["items"]})
    assert client.get(url, params={"page_size": 101}).status_code == 422
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 3, "hr_officer")
    assert client.post(url, json=review_payload()).status_code == 201
    original_id = first["items"][0]["id"]
    assert client.put(f"{url}/{original_id}", json={**review_payload(), "review_period": "2027"}).status_code == 200
    with factory() as session:
        assert session.query(PerformanceScore).filter_by(id=original_id).one().evaluator_id == 1
        assert session.query(AuditLog).filter_by(target_table="performance_score", target_id=original_id,
                                               action="performance_review.update").one().performed_by_id == 3
        session.query(SystemUser).filter_by(id=3).one().is_active = False
        session.commit()
    assert client.post(url, json={**review_payload(), "review_period": "2027"}).status_code == 403


def test_employee_history_filters_employee_tenant_and_relationships(api):
    client, factory = api
    employee_id = client.post("/api/employees", json=employee_payload()).json()["id"]
    other_id = client.post("/api/employees", json=employee_payload(first_name="Other")).json()["id"]
    with factory() as session:
        # A foreign title reference and cross-tenant commendation junction must
        # not expose that title or award through an otherwise local employee.
        session.add_all([
            PromotionHistory(organization_id=1, employee_id=employee_id, from_title_id=1, to_title_id=2, approved_by_id=1, basis="time_based", notes="Own promotion"),
            PromotionHistory(organization_id=1, employee_id=other_id, from_title_id=1, to_title_id=1, approved_by_id=1, basis="time_based", notes="Other employee"),
            Sanction(organization_id=1, sanction_ref="OWN", employee_id=employee_id, sanction_type="verbal_warning", reason="Own reason", delay_months=1, issued_by_id=1),
            Sanction(organization_id=2, sanction_ref="FOREIGN", employee_id=employee_id, sanction_type="verbal_warning", reason="Foreign reason", delay_months=1, issued_by_id=2),
        ])
        awards = [Commendation(organization_id=t, commendation_ref=f"AWARD-{t}", title=f"Award-{t}", description="Synthetic", category=1, months_impact=1, issued_by_id=t) for t in (1, 2)]
        session.add_all(awards); session.flush()
        session.add_all([CommendationEmployee(commendation_id=a.id, employee_id=employee_id) for a in awards])
        session.commit()
    for kind in ("promotions", "commendations", "sanctions"):
        url = f"/api/employees/{employee_id}/history/{kind}"
        result = client.get(url)
        assert result.status_code == 200, result.text
        assert result.json()["total"] == 1
        assert "Foreign" not in result.text and "Other employee" not in result.text
        assert client.get(f"/api/employees/20/history/{kind}").status_code == 404
        assert client.get(url, params={"page": 2, "page_size": 1}).json()["items"] == []
    promotion = client.get(f"/api/employees/{employee_id}/history/promotions").json()["items"][0]
    assert promotion["heading"] == "L7 → Unavailable title"
    assert promotion["from_title_name"] == "L7"
    assert promotion["to_title_name"] is None
    assert promotion["basis"] == "time_based"
    award = client.get(f"/api/employees/{employee_id}/history/commendations").json()["items"][0]
    assert (award["reference"], award["category"], award["months_impact"]) == ("AWARD-1", 1, 1)
    sanction = client.get(f"/api/employees/{employee_id}/history/sanctions").json()["items"][0]
    assert (sanction["sanction_type"], sanction["delay_months"], sanction["is_resolved"]) == ("verbal_warning", 1, False)
    assert client.get(f"/api/employees/{employee_id}/history/unknown").status_code == 422


def test_create_list_and_detail_are_scoped_to_server_context(api):
    client, _ = api

    created = client.post("/api/employees", json=employee_payload())
    assert created.status_code == 201
    employee = created.json()
    assert employee["organization_id"] == 1
    assert employee["employee_id"] == "EMP-0001"
    assert employee["title_name"] == "L7 - Entry Level"
    assert employee["title_currency"] == "EUR"
    assert employee["org_unit_name"] is None
    assert employee["reports_to_name"] is None

    listed = client.get("/api/employees")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert [row["id"] for row in listed.json()["items"]] == [employee["id"]]

    hidden = client.get("/api/employees/20")
    assert hidden.status_code == 404
    assert hidden.json() == {"detail": "Employee not found."}


def test_service_list_enforces_tenant_scope(api):
    _, session_factory = api
    with session_factory() as session:
        first_tenant, total = list_employees(session, 1)
        second_tenant, other_total = list_employees(session, 2)
    assert first_tenant == []
    assert total == 0
    assert [employee.id for employee in second_tenant] == [20]
    assert other_total == 1


def test_employee_race_ignores_foreign_tenant_rule(api):
    client, session_factory = api
    employee_id = client.post("/api/employees", json=employee_payload()).json()["id"]
    # A malformed cross-tenant reference must not affect the local employee.
    with session_factory() as session:
        session.add(PromotionRule(organization_id=2, from_title_id=1, to_title_id=2, base_months=36, is_active=True))
        session.commit()
    response = client.get(f"/api/employees/{employee_id}")
    assert response.status_code == 200
    assert response.json()["race"]["months_remaining"] is None
    assert response.json()["race"]["steps"] == []


def test_profile_exposes_shared_race_dates_and_milestones_without_private_data(api):
    client, factory = api
    with factory() as session:
        session.add(Title(id=3, organization_id=1, name="L6", label="Specialist", degree_requirement="any",
                          base_salary_min=3000, base_salary_max=5000))
        session.add(PromotionRule(organization_id=1, from_title_id=1, to_title_id=3, base_months=36, is_active=True))
        session.commit()
    employee_id = client.post("/api/employees", json=employee_payload(join_date="2024-02-01")).json()["id"]
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, "hr_officer")
    response = client.get(f"/api/employees/{employee_id}")
    assert response.status_code == 200
    data = response.json()
    assert "personal_email" not in data and "date_of_birth" not in data
    race = data["race"]
    assert race["race_start"].startswith("2024-02-01")
    assert race["expected_promotion_date"].startswith("2027-02-01")
    assert race["current_title"] == "L7" and race["next_title"] == "L6"
    assert [step["label"] for step in race["steps"]] == ["L7.1", "L7.2", "L6"]
    assert race["steps"][-1]["kind"] == "promotion"
    assert 0 <= race["progress_pct"] <= 100


def test_options_include_only_current_tenant_records(api):
    client, _ = api
    created = client.post("/api/employees", json=employee_payload()).json()

    response = client.get("/api/employees/options")
    assert response.status_code == 200
    options = response.json()
    assert options["titles"] == [{"id": 1, "label": "L7 - Entry Level"}]
    assert options["org_units"] == [{"id": 1, "label": "Engineering (department)"}]
    assert options["managers"] == [
        {"id": created["id"], "label": "Ada Lovelace (EMP-0001)"}
    ]
    serialized = str(options)
    assert "Foreign Unit" not in serialized
    assert "Other Tenant" not in serialized


def test_create_records_actor_and_tenant_in_audit_log(api):
    client, session_factory = api
    response = client.post("/api/employees", json=employee_payload())
    assert response.status_code == 201

    with session_factory() as session:
        audit = session.query(AuditLog).one()
        assert audit.organization_id == 1
        assert audit.performed_by_id == 1
        assert audit.performed_by_username == "local-admin"
        assert audit.action == "employee.create"
        assert audit.target_id == response.json()["id"]
        assert '"employee_id": "EMP-0001"' in audit.after_value
        assert '"first_name": "Ada"' in audit.after_value
        assert '"work_email": null' in audit.after_value


def test_create_rejects_foreign_tenant_title(api):
    client, session_factory = api
    response = client.post("/api/employees", json=employee_payload(title_id=2))

    assert response.status_code == 422
    assert response.json() == {"detail": "Title is not available in this organization."}
    with session_factory() as session:
        assert session.query(Employee).filter(Employee.organization_id == 1).count() == 0
        assert session.query(AuditLog).count() == 0


def test_create_rejects_foreign_tenant_org_unit(api):
    client, _ = api
    response = client.post("/api/employees", json=employee_payload(org_unit_id=2))
    assert response.status_code == 422
    assert response.json() == {
        "detail": "Organization unit is not available in this organization."
    }


def test_request_cannot_supply_organization_context(api):
    client, _ = api
    response = client.post(
        "/api/employees",
        json=employee_payload(organization_id=2),
    )
    assert response.status_code == 422


def test_update_rejects_foreign_manager_and_preserves_employee(api):
    client, _ = api
    created = client.post("/api/employees", json=employee_payload()).json()

    response = client.patch(
        f"/api/employees/{created['id']}",
        json={"reports_to_id": 20},
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "Manager is not available in this organization."}
    unchanged = client.get(f"/api/employees/{created['id']}").json()
    assert unchanged["reports_to_id"] is None


def test_failed_update_rolls_back_earlier_field_changes(api):
    client, session_factory = api
    created = client.post("/api/employees", json=employee_payload()).json()

    response = client.patch(
        f"/api/employees/{created['id']}",
        json={"org_unit_id": 1, "base_salary": 9000},
    )
    assert response.status_code == 422
    with session_factory() as session:
        employee = session.get(Employee, created["id"])
        assert employee.org_unit_id is None
        assert employee.base_salary == 2600
        assert session.query(AuditLog).filter_by(action="employee.update").count() == 0


def test_update_rejects_reporting_cycle_and_audits_valid_change(api):
    client, session_factory = api
    first = client.post("/api/employees", json=employee_payload()).json()
    second = client.post(
        "/api/employees",
        json=employee_payload(first_name="Grace", last_name="Hopper", reports_to_id=first["id"]),
    ).json()

    cycle = client.patch(
        f"/api/employees/{first['id']}",
        json={"reports_to_id": second["id"]},
    )
    assert cycle.status_code == 422
    assert cycle.json() == {"detail": "The manager assignment would create a reporting cycle."}

    updated = client.patch(
        f"/api/employees/{first['id']}",
        json={"position": "Senior Software Engineer", "base_salary": 2800},
    )
    assert updated.status_code == 200
    assert updated.json()["position"] == "Senior Software Engineer"
    with session_factory() as session:
        update_audits = session.query(AuditLog).filter_by(action="employee.update").all()
        assert len(update_audits) == 1
        assert '"position": "Software Engineer"' in update_audits[0].before_value
        assert '"position": "Senior Software Engineer"' in update_audits[0].after_value


def test_payload_and_business_validation_return_clear_errors(api):
    client, _ = api
    empty_update = client.patch("/api/employees/1", json={})
    assert empty_update.status_code == 422

    invalid_salary = client.post("/api/employees", json=employee_payload(base_salary=9000))
    assert invalid_salary.status_code == 422

    invalid_dates = client.post(
        "/api/employees",
        json=employee_payload(date_of_birth="2025-01-01", join_date="2024-01-01"),
    )
    assert invalid_dates.status_code == 422

    null_required_field = client.patch("/api/employees/1", json={"base_salary": None})
    assert null_required_field.status_code == 422


def test_list_search_status_pagination_and_ordering(api):
    client, _ = api
    client.post("/api/employees", json=employee_payload(first_name="Zoe", last_name="Alpha"))
    client.post(
        "/api/employees",
        json=employee_payload(first_name="Amy", last_name="Zulu", status="inactive"),
    )
    client.post("/api/employees", json=employee_payload(first_name="Ada", last_name="Alpha"))

    first_page = client.get("/api/employees?page=1&page_size=1").json()
    second_page = client.get("/api/employees?page=2&page_size=1").json()
    assert first_page["total"] == 3
    assert first_page["items"][0]["first_name"] == "Ada"
    assert second_page["items"][0]["first_name"] == "Zoe"

    searched = client.get("/api/employees?search=Zulu&status=inactive").json()
    assert searched["total"] == 1
    assert searched["items"][0]["first_name"] == "Amy"


def test_hr_detail_hides_personal_fields_and_restricts_updates(api):
    client, _ = api
    created = client.post(
        "/api/employees",
        json=employee_payload(
            date_of_birth="1990-01-01",
            personal_email="ada@example.test",
            linkedin_url="https://example.test/ada",
        ),
    ).json()
    app = client.app
    app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(
        1, None, "hr_officer"
    )

    detail = client.get(f"/api/employees/{created['id']}")
    assert detail.status_code == 200
    assert "date_of_birth" not in detail.json()
    assert "personal_email" not in detail.json()
    assert "degree" not in detail.json()
    assert detail.json()["linkedin_url"] == "https://example.test/ada"

    forbidden = client.patch(
        f"/api/employees/{created['id']}", json={"base_salary": 2700}
    )
    assert forbidden.status_code == 403

    private_create = client.post(
        "/api/employees",
        json=employee_payload(
            first_name="Grace",
            last_name="Hopper",
            personal_email="grace@example.test",
        ),
    )
    assert private_create.status_code == 403


def test_audit_snapshot_records_work_field_changes(api):
    client, session_factory = api
    created = client.post("/api/employees", json=employee_payload()).json()

    response = client.patch(
        f"/api/employees/{created['id']}",
        json={"work_email": "ada@work.example", "position": "Senior Engineer"},
    )
    assert response.status_code == 200

    with session_factory() as session:
        audit = session.query(AuditLog).filter_by(action="employee.update").one()
        assert '"work_email": null' in audit.before_value
        assert '"work_email": "ada@work.example"' in audit.after_value
        assert '"position": "Software Engineer"' in audit.before_value
        assert '"position": "Senior Engineer"' in audit.after_value


def test_inactive_employee_cannot_be_assigned_as_manager(api):
    client, _ = api
    inactive = client.post(
        "/api/employees",
        json=employee_payload(
            first_name="Inactive", last_name="Manager", status="inactive"
        ),
    ).json()

    response = client.post(
        "/api/employees",
        json=employee_payload(
            first_name="New", last_name="Employee", reports_to_id=inactive["id"]
        ),
    )
    assert response.status_code == 422
    assert response.json() == {"detail": "Manager must be active."}


def test_foreign_actor_rolls_back_employee_counter_and_audit(api):
    client, session_factory = api
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(
        1, 2, "admin"
    )

    response = client.post("/api/employees", json=employee_payload())
    assert response.status_code == 422
    assert response.json() == {"detail": "The acting user is not valid for this organization."}

    with session_factory() as session:
        assert session.query(Employee).filter_by(organization_id=1).count() == 0
        assert session.query(ReferenceCounter).filter_by(organization_id=1).count() == 0
        assert session.query(AuditLog).filter_by(organization_id=1).count() == 0


@pytest.mark.parametrize("role,expected", [("admin", True), ("hr_officer", False), ("unknown", False)])
def test_employee_options_capability_comes_from_authorized_context(api, role, expected):
    client, _ = api
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, None, role)
    response = client.get("/api/employees/options")
    assert response.status_code == 200
    assert response.json()["can_edit_admin_fields"] is expected
    assert {row["id"] for row in response.json()["titles"]} == {1}


@pytest.mark.parametrize("field,value", [
    ("first_name", "Ada"), ("last_name", "Lovelace"), ("degree", "BSc"),
    ("title_id", 1), ("base_salary", 2600), ("date_of_birth", "1990-01-01"),
    ("phone", "12345"), ("personal_email", "private@example.test"), ("address", "Private address"),
])
def test_hr_patch_rejects_all_admin_fields_even_when_values_are_unchanged(api, field, value):
    client, _ = api
    employee = client.post("/api/employees", json=employee_payload()).json()
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, None, "hr_officer")
    response = client.patch(f"/api/employees/{employee['id']}", json={field: value, "position": "Changed"})
    assert response.status_code == 403
    assert client.get(f"/api/employees/{employee['id']}").json()["position"] == "Software Engineer"


def test_hr_can_create_standard_record_and_patch_only_work_fields(api):
    client, _ = api
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, None, "hr_officer")
    created = client.post("/api/employees", json=employee_payload())
    assert created.status_code == 201
    assert "personal_email" not in created.json()
    response = client.patch(f"/api/employees/{created.json()['id']}", json={
        "position": "Senior Engineer", "join_date": "2024-03-01", "status": "on_leave",
        "work_email": "ada@work.example", "work_phone": "12345", "linkedin_url": "https://example.test/ada",
        "org_unit_id": None, "reports_to_id": None,
    })
    assert response.status_code == 200
    assert response.json()["position"] == "Senior Engineer"
    assert response.json()["linkedin_url"] == "https://example.test/ada"
    assert "date_of_birth" not in response.json()


@pytest.mark.parametrize("role", ["admin", "hr_officer"])
def test_directory_full_name_and_work_email_search_never_matches_private_email(api, role):
    client, _ = api
    created = client.post("/api/employees", json=employee_payload(
        work_email="ada.directory@work.example", personal_email="secret-private@example.test",
    )).json()
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, None, role)
    for search in ["Ada Lovelace", "ADA LOVELACE", "ada.directory@WORK.example"]:
        response = client.get("/api/employees", params={"search": search})
        assert response.status_code == 200
        assert [row["id"] for row in response.json()["items"]] == [created["id"]]
    for search in ["secret-private", "Other Tenant"]:
        assert client.get("/api/employees", params={"search": search}).json()["total"] == 0


def test_directory_org_unit_filter_is_tenant_scoped_and_combines_with_search_status_and_paging(api):
    client, factory = api
    for first, last, status, unit in [("Ada", "Zulu", "active", 1),
                                      ("Ada", "Alpha", "active", 1),
                                      ("Ada", "Inactive", "inactive", 1),
                                      ("Ada", "Unassigned", "active", None)]:
        response = client.post("/api/employees", json=employee_payload(
            first_name=first, last_name=last, status=status, org_unit_id=unit,
        ))
        assert response.status_code == 201
    params = {"org_unit_id": 1, "search": "Ada", "status": "active", "page_size": 1}
    first = client.get("/api/employees", params=params).json()
    second = client.get("/api/employees", params=params | {"page": 2}).json()
    assert first["total"] == second["total"] == 2
    assert first["items"][0]["last_name"] == "Alpha"
    assert second["items"][0]["last_name"] == "Zulu"
    with factory() as session:
        # Even a corrupted local row pointing at a foreign unit must not match.
        local = session.query(Employee).filter_by(organization_id=1, last_name="Unassigned").one()
        local.org_unit_id = 2
        session.commit()
    for foreign_or_missing in [2, 99999]:
        response = client.get("/api/employees", params={"org_unit_id": foreign_or_missing})
        assert response.status_code == 200
        assert response.json()["items"] == []
        assert response.json()["total"] == 0
    assert client.get("/api/employees", params={"org_unit_id": 0}).status_code == 422
    choices = client.get("/api/employees/options").json()["org_units"]
    assert [row["id"] for row in choices] == [1]


def _delete_employee(client, employee, reference=None):
    return client.request("DELETE", f"/api/employees/{employee['id']}", json={
        "employee_reference": employee["employee_id"] if reference is None else reference,
    })


def _deletion_dependencies(session, employee_id, peer_id):
    from src.database.models import SalaryIncrementHistory
    session.get(OrgUnit, 1).head_employee_id = employee_id
    session.get(Employee, peer_id).reports_to_id = employee_id
    award = Commendation(organization_id=1, commendation_ref="COM-delete", title="Team", category=1,
                         months_impact=-1, issued_by_id=1, employees=[session.get(Employee, employee_id), session.get(Employee, peer_id)])
    session.add_all([
        award,
        Sanction(organization_id=1, sanction_ref="SAN-delete", employee_id=employee_id, sanction_type="written_warning", reason="Synthetic", delay_months=1, issued_by_id=1),
        PromotionHistory(organization_id=1, employee_id=employee_id, from_title_id=1, to_title_id=1, approved_by_id=1, basis="time_based"),
        SalaryIncrementHistory(organization_id=1, employee_id=employee_id, approved_by_id=1, salary_before=2500, salary_after=2600, increment_type="fixed", increment_value=100),
        PerformanceScore(organization_id=1, employee_id=employee_id, evaluator_id=1, score=80, max_score=100),
    ])
    session.commit()
    return award.id


def test_employee_deletion_cleans_all_dependencies_and_preserves_awards_and_audits(api):
    import json
    from src.database.models import SalaryIncrementHistory
    client, factory = api
    target = client.post("/api/employees", json=employee_payload()).json()
    peer = client.post("/api/employees", json=employee_payload(first_name="Grace", last_name="Hopper")).json()
    with factory() as session:
        award_id = _deletion_dependencies(session, target["id"], peer["id"])
    response = _delete_employee(client, target)
    assert response.status_code == 204, response.text
    with factory() as session:
        assert session.get(Employee, target["id"]) is None
        assert session.get(Employee, peer["id"]).reports_to_id is None
        assert session.get(OrgUnit, 1).head_employee_id is None
        for model in [Sanction, PromotionHistory, SalaryIncrementHistory, PerformanceScore]:
            assert session.query(model).filter_by(employee_id=target["id"]).count() == 0
        assert session.get(Commendation, award_id) is not None
        assert [row.employee_id for row in session.query(CommendationEmployee).filter_by(commendation_id=award_id)] == [peer["id"]]
        audit = session.query(AuditLog).filter_by(action="employee.delete").one()
        assert json.loads(audit.before_value)["employee_id"] == target["employee_id"]
        assert json.loads(audit.after_value)["cleanup_counts"]["performance_score"] == 1
        assert "deleted" in audit.description
        assert session.query(AuditLog).count() == 3
        assert session.get(Employee, 20) is not None
    assert _delete_employee(client, target).status_code == 404


def test_employee_delete_requires_admin_correct_reference_and_local_target(api):
    from src.services.employee_service import delete_employee, EmployeeActor, EmployeePermissionError
    client, factory = api
    target = client.post("/api/employees", json=employee_payload()).json()
    assert _delete_employee(client, target, "wrong-reference").status_code == 409
    assert client.request("DELETE", "/api/employees/20", json={"employee_reference": "EMP-0001"}).status_code == 404
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, None, "hr_officer")
    assert _delete_employee(client, target).status_code == 403
    with factory() as session:
        with pytest.raises(EmployeePermissionError):
            delete_employee(session, EmployeeActor(1, role="hr_officer"), target["id"], target["employee_id"])
        assert session.get(Employee, target["id"]) is not None
        assert session.query(AuditLog).count() == 1


@pytest.mark.parametrize("kind", ["head", "manager", "sanction", "promotion", "increment", "performance", "award", "award_recipient", "outgoing"])
def test_employee_delete_fails_closed_for_foreign_or_corrupt_dependencies(api, kind):
    from src.database.models import SalaryIncrementHistory
    client, factory = api
    target = client.post("/api/employees", json=employee_payload()).json()
    with factory() as session:
        if kind == "head":
            session.get(OrgUnit, 2).head_employee_id = target["id"]
        elif kind == "manager":
            session.get(Employee, 20).reports_to_id = target["id"]
        elif kind == "outgoing":
            session.get(Employee, target["id"]).org_unit_id = 2
        elif kind in ("award", "award_recipient"):
            session.add(Commendation(organization_id=2 if kind == "award" else 1, commendation_ref="COM-corrupt", title="Synthetic", category=1, months_impact=-1, issued_by_id=2 if kind == "award" else 1,
                                    employees=[session.get(Employee, target["id"]), session.get(Employee, 20)]))
        else:
            constructors = {
                "sanction": lambda: Sanction(organization_id=2, employee_id=target["id"], sanction_ref="SAN-corrupt", sanction_type="verbal_warning", reason="Synthetic", delay_months=1, issued_by_id=2),
                "promotion": lambda: PromotionHistory(organization_id=2, employee_id=target["id"], from_title_id=2, to_title_id=2, approved_by_id=2, basis="time_based"),
                "increment": lambda: SalaryIncrementHistory(organization_id=2, employee_id=target["id"], approved_by_id=2, salary_before=1, salary_after=2, increment_type="fixed", increment_value=1),
                "performance": lambda: PerformanceScore(organization_id=2, employee_id=target["id"], evaluator_id=2, score=80, max_score=100),
            }
            session.add(constructors[kind]())
        session.commit()
    response = _delete_employee(client, target)
    assert response.status_code == 409
    assert response.json() == {"detail": "Employee relationships are inconsistent. Resolve them before deletion."}
    with factory() as session:
        assert session.get(Employee, target["id"]) is not None
        assert session.get(Employee, 20) is not None
        assert session.query(AuditLog).count() == 1


def test_employee_delete_audit_failure_rolls_back_every_cleanup(api):
    from sqlalchemy import event
    from sqlalchemy.exc import IntegrityError
    client, factory = api
    target = client.post("/api/employees", json=employee_payload()).json()
    peer = client.post("/api/employees", json=employee_payload(first_name="Grace", last_name="Hopper")).json()
    with factory() as session:
        award_id = _deletion_dependencies(session, target["id"], peer["id"])
    def fail_audit(session, flush_context, instances):
        if any(isinstance(row, AuditLog) and row.action == "employee.delete" for row in session.new):
            raise IntegrityError("synthetic audit failure", {}, None)
    event.listen(Session, "before_flush", fail_audit)
    try:
        response = _delete_employee(client, target)
    finally:
        event.remove(Session, "before_flush", fail_audit)
    assert response.status_code == 409
    with factory() as session:
        assert session.get(Employee, target["id"]) is not None
        assert session.get(Employee, peer["id"]).reports_to_id == target["id"]
        assert session.get(OrgUnit, 1).head_employee_id == target["id"]
        assert session.query(PerformanceScore).filter_by(employee_id=target["id"]).count() == 1
        assert session.query(Sanction).filter_by(employee_id=target["id"]).count() == 1
        assert session.query(CommendationEmployee).filter_by(commendation_id=award_id).count() == 2
        assert session.query(AuditLog).count() == 2


def test_employee_delete_succeeds_with_foreign_keys_enforced(api):
    client, factory = api
    target = client.post("/api/employees", json=employee_payload()).json()
    peer = client.post("/api/employees", json=employee_payload(first_name="Grace", last_name="Hopper")).json()
    with factory() as session:
        _deletion_dependencies(session, target["id"], peer["id"])
        session.connection().exec_driver_sql("PRAGMA foreign_keys=ON")
        assert session.connection().exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
    try:
        response = _delete_employee(client, target)
        assert response.status_code == 204, response.text
        with factory() as session:
            assert session.connection().exec_driver_sql("PRAGMA foreign_key_check").fetchall() == []
    finally:
        with factory() as session:
            session.connection().exec_driver_sql("PRAGMA foreign_keys=OFF")


def _assignment_title(session, name, degree="any"):
    title = Title(organization_id=1, name=name, label=f"Synthetic {name}", degree_requirement=degree,
                  base_salary_min=2000, base_salary_max=3000)
    session.add(title); session.commit()
    return title.id


def test_standard_create_uses_newest_degree_match_and_rejects_stale_explicit_title(api):
    client, factory = api
    with factory() as session:
        newest = _assignment_title(session, "Custom Graduate", "BSc")
        # Editing the older title does not make it the newest configured match.
        session.get(Title, 1).label = "Recently edited old title"
        session.commit()
    mapping = client.get("/api/employees/options").json()["starting_title_ids"]
    assert mapping == {"BSc": newest, "MSc": None, "PhD": None, "Other": None}
    stale = client.post("/api/employees", json=employee_payload())
    assert stale.status_code == 422
    assert "does not match" in stale.json()["detail"]
    omitted = employee_payload(); omitted.pop("title_id")
    created = client.post("/api/employees", json=omitted)
    assert created.status_code == 201
    assert created.json()["title_id"] == newest
    with factory() as session:
        assert session.query(Employee).filter_by(organization_id=1).count() == 1
        assert session.query(AuditLog).count() == 1


@pytest.mark.parametrize("degree,name", [("BSc", "L7"), ("MSc", "L6"), ("PhD", "L5"), ("Other", "Other")])
def test_standard_create_exact_default_names_and_other_mapping(api, degree, name):
    client, factory = api
    with factory() as session:
        session.get(Title, 1).degree_requirement = "any"
        session.commit()
        chosen = 1 if name == "L7" else _assignment_title(session, name)
    data = employee_payload(degree=degree); data.pop("title_id")
    created = client.post("/api/employees", json=data)
    assert created.status_code == 201, created.text
    assert created.json()["title_id"] == chosen
    assert client.get("/api/employees/options").json()["starting_title_ids"][degree] == chosen


def test_missing_starting_title_fails_closed_without_creating_data(api):
    client, factory = api
    with factory() as session:
        session.get(Title, 1).name = "Custom unconfigured"
        session.get(Title, 1).degree_requirement = "any"
        # A foreign tenant's matching title is never a fallback for this tenant.
        session.commit()
    assert client.get("/api/employees/options").json()["starting_title_ids"]["BSc"] is None
    data = employee_payload(); data.pop("title_id")
    response = client.post("/api/employees", json=data)
    assert response.status_code == 422
    assert "Ask an administrator" in response.json()["detail"]
    with factory() as session:
        assert session.query(Employee).filter_by(organization_id=1).count() == 0
        assert session.query(AuditLog).count() == 0
        assert session.query(ReferenceCounter).count() == 0
        assert session.get(Title, 1).name == "Custom unconfigured"


def test_standard_edit_and_import_owned_create_preserve_explicit_title_assignment(api):
    from backend.app.schemas.employees import EmployeeCreate
    from src.services.employee_service import _create_employee, EmployeeActor
    from src.services.onboarding_service import starting_title
    client, factory = api
    created = client.post("/api/employees", json=employee_payload()).json()
    with factory() as session:
        explicit = _assignment_title(session, "Senior custom", "MSc")
        assert starting_title(session, 1, "BSc").id == 1
        imported = _create_employee(session, EmployeeActor(1, 1, "admin"),
                                    EmployeeCreate(**employee_payload(first_name="Imported", title_id=explicit)).model_dump(), commit=False)
        session.commit()
        assert imported.title_id == explicit
    edited = client.patch(f"/api/employees/{created['id']}", json={"title_id": explicit})
    assert edited.status_code == 200
    assert edited.json()["title_id"] == explicit


def test_employee_directory_includes_only_own_work_labels(api):
    client, factory = api
    created = client.post('/api/employees', json=employee_payload(work_email='ada@example.test', org_unit_id=1))
    assert created.status_code == 201
    row = client.get('/api/employees').json()['items'][0]
    assert row['work_email'] == 'ada@example.test'
    with factory() as session:
        own = session.get(Employee, created.json()['id'])
        assert row['title_name'] == own.title.name
        assert row['org_unit_name'] == own.org_unit.name
        foreign = session.query(Title).filter_by(organization_id=2).first()
        own.title_id = foreign.id
        session.commit()
    row = client.get('/api/employees').json()['items'][0]
    assert row['title_name'] is None
    assert not {'personal_email', 'address', 'phone', 'date_of_birth', 'base_salary'} & row.keys()
