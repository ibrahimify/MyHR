"""Job title API tenancy, validation, dependency, and audit tests."""

from collections.abc import Iterator
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.context import OrganizationContext, get_authorized_session, get_organization_context
from app.main import create_app
from app.schemas.titles import TitleCreate
from src.database.models import (
    AuditLog,
    Base,
    Employee,
    Organization,
    PromotionHistory,
    PromotionRule,
    SystemUser,
    Title,
)


@pytest.fixture()
def api() -> Iterator[tuple[TestClient, sessionmaker]]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    Base.metadata.create_all(engine)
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
                currency="EUR",
                annual_increment_type="percentage",
                annual_increment_value=3,
                promotion_salary_increase_pct=15,
            ),
            Title(
                id=2,
                organization_id=2,
                name="L7",
                label="Foreign Entry Level",
                degree_requirement="BSc",
                base_salary_min=4000,
                base_salary_max=5000,
                currency="USD",
                annual_increment_type="fixed",
                annual_increment_value=200,
                promotion_salary_increase_pct=20,
            ),
            SystemUser(
                id=1,
                organization_id=1,
                username="local-admin",
                password_hash="not-used",
                role="admin",
                full_name="Local Administrator",
            ),
            SystemUser(
                id=2,
                organization_id=2,
                username="foreign-admin",
                password_hash="not-used",
                role="admin",
                full_name="Foreign Administrator",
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


def title_payload(**overrides):
    return {
        "name": "L6",
        "label": "Specialist",
        "degree_requirement": "MSc",
        "base_salary_min": 3000,
        "base_salary_max": 4200,
        "currency": "eur",
        "annual_increment_type": "percentage",
        "annual_increment_value": 4,
        "promotion_salary_increase_pct": 18,
    } | overrides


def test_create_list_update_and_delete_record_atomic_audits(api):
    client, session_factory = api

    created = client.post("/api/titles", json=title_payload())
    assert created.status_code == 201
    title_id = created.json()["id"]
    assert created.json()["currency"] == "EUR"
    assert created.json()["can_delete"] is True

    listed = client.get("/api/titles")
    assert listed.status_code == 200
    assert [item["name"] for item in listed.json()["items"]] == ["L6", "L7"]
    assert "Foreign Entry Level" not in str(listed.json())

    updated = client.patch(
        f"/api/titles/{title_id}",
        json={"label": "Senior Specialist", "annual_increment_value": 4.5},
    )
    assert updated.status_code == 200
    assert updated.json()["label"] == "Senior Specialist"
    assert updated.json()["annual_increment_value"] == 4.5

    deleted = client.delete(f"/api/titles/{title_id}")
    assert deleted.status_code == 204
    with session_factory() as session:
        actions = [row.action for row in session.query(AuditLog).order_by(AuditLog.id).all()]
        assert actions == ["title.create", "title.update", "title.delete"]
        assert session.query(Title).filter_by(id=title_id).first() is None


def test_duplicate_name_and_label_are_case_insensitive_within_tenant(api):
    client, session_factory = api

    duplicate_name = client.post("/api/titles", json=title_payload(name="l7"))
    assert duplicate_name.status_code == 409
    assert duplicate_name.json() == {"detail": "A title with this name already exists."}
    duplicate_label = client.post("/api/titles", json=title_payload(label="entry level"))
    assert duplicate_label.status_code == 409

    with session_factory() as session:
        assert session.query(Title).filter_by(organization_id=1).count() == 1
        assert session.query(AuditLog).filter_by(organization_id=1).count() == 0


@pytest.mark.parametrize(
    ("changes", "expected_detail"),
    [
        ({"base_salary_min": 5000}, "Minimum salary cannot exceed maximum salary."),
        ({"currency": "EURO"}, "Currency must be a three-letter code."),
    ],
)
def test_update_validates_the_complete_title(changes, expected_detail, api):
    client, _ = api
    response = client.patch("/api/titles/1", json=changes)
    assert response.status_code == 422
    assert response.json() == {"detail": expected_detail}
    item = client.get("/api/titles").json()["items"][0]
    assert item["base_salary_min"] == 2000
    assert item["currency"] == "EUR"


def test_schema_rejects_unknown_tenant_null_and_nonfinite_values(api):
    client, _ = api
    injected = client.post("/api/titles", json=title_payload(organization_id=2))
    assert injected.status_code == 422
    assert client.patch("/api/titles/1", json={}).status_code == 422
    assert client.patch("/api/titles/1", json={"label": None}).status_code == 422
    with pytest.raises(ValidationError, match="finite number"):
        TitleCreate.model_validate(title_payload(base_salary_min=float("nan")))


def test_foreign_titles_are_hidden_from_read_update_and_delete(api):
    client, _ = api
    listed = client.get("/api/titles").json()
    assert listed["total"] == 1
    assert "Foreign Entry Level" not in str(listed)
    assert client.patch("/api/titles/2", json={"label": "Changed"}).status_code == 404
    assert client.delete("/api/titles/2").status_code == 404


def test_hr_officer_cannot_access_title_management(api):
    client, _ = api
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, "hr_officer")
    assert client.get("/api/titles").status_code == 403
    assert client.post("/api/titles", json=title_payload()).status_code == 403
    assert client.patch("/api/titles/1", json={"label": "Changed"}).status_code == 403
    assert client.delete("/api/titles/1").status_code == 403


def test_delete_is_blocked_by_employee_rule_and_promotion_history(api):
    client, session_factory = api
    with session_factory() as session:
        second = Title(
            organization_id=1,
            name="L6",
            label="Specialist",
            degree_requirement="MSc",
            base_salary_min=3000,
            base_salary_max=4200,
        )
        third = Title(
            organization_id=1,
            name="L5",
            label="Senior Specialist",
            degree_requirement="MSc",
            base_salary_min=4200,
            base_salary_max=5600,
        )
        fourth = Title(
            organization_id=1,
            name="L4",
            label="Principal Specialist",
            degree_requirement="MSc",
            base_salary_min=5600,
            base_salary_max=7000,
        )
        session.add_all([second, third, fourth])
        session.flush()
        session.add(Employee(
            organization_id=1,
            employee_id="EMP-0001",
            first_name="Ada",
            last_name="Lovelace",
            degree="BSc",
            position="Engineer",
            join_date=datetime(2024, 1, 1),
            base_salary=2500,
            status="active",
            title_id=1,
        ))
        session.add(PromotionRule(
            organization_id=1,
            from_title_id=second.id,
            to_title_id=third.id,
            base_months=36,
        ))
        session.add(PromotionHistory(
            organization_id=1,
            employee_id=1,
            from_title_id=third.id,
            to_title_id=fourth.id,
            approved_by_id=1,
            basis="time_based",
            months_taken=36,
        ))
        session.commit()
        second_id, third_id, fourth_id = second.id, third.id, fourth.id

    for title_id in (1, second_id, third_id, fourth_id):
        response = client.delete(f"/api/titles/{title_id}")
        assert response.status_code == 409

    items = {item["id"]: item for item in client.get("/api/titles").json()["items"]}
    assert items[1]["employee_count"] == 1
    assert items[second_id]["outgoing_rule_count"] == 1
    assert items[third_id]["incoming_rule_count"] == 1
    assert items[third_id]["promotion_history_count"] == 1
    assert items[fourth_id]["promotion_history_count"] == 1
    assert all(items[title_id]["can_delete"] is False for title_id in items)


def test_fallback_title_cannot_be_renamed_or_deleted(api):
    client, session_factory = api
    with session_factory() as session:
        fallback = Title(
            organization_id=1,
            name="Other",
            label="Other",
            degree_requirement="any",
            base_salary_min=0,
            base_salary_max=1,
        )
        session.add(fallback)
        session.commit()
        fallback_id = fallback.id

    assert client.patch(f"/api/titles/{fallback_id}", json={"name": "Misc"}).status_code == 409
    assert client.delete(f"/api/titles/{fallback_id}").status_code == 409
    assert client.get("/api/titles").json()["items"][-1]["name"] == "Other"


def test_delete_integrity_conflict_rolls_back_title_and_audit(api):
    client, session_factory = api

    def dependency_race(session):
        if any(isinstance(row, Title) for row in session.deleted):
            raise IntegrityError("synthetic concurrent dependency", {}, None)

    event.listen(Session, "before_commit", dependency_race)
    try:
        response = client.delete("/api/titles/1")
    finally:
        event.remove(Session, "before_commit", dependency_race)
    assert response.status_code == 409
    with session_factory() as session:
        assert session.get(Title, 1) is not None
        assert session.query(AuditLog).count() == 0
