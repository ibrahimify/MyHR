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


@pytest.mark.parametrize("field", ["annual_increment_value", "promotion_salary_increase_pct"])
def test_percentage_bounds_and_legacy_values_require_explicit_correction(field, api):
    client, session_factory = api
    assert client.post("/api/titles", json=title_payload(**{field: 100.01})).status_code == 422
    assert client.patch("/api/titles/1", json={field: 100}).status_code == 200
    assert client.patch("/api/titles/1", json={field: 100.01}).status_code == 422
    with session_factory() as session:
        setattr(session.get(Title, 1), field, 150)
        session.commit()
        audits_before = session.query(AuditLog).count()
    # Legacy data remains readable and is never silently clamped during a read or failed edit.
    assert client.get("/api/titles").json()["items"][0][field] == 150
    assert client.patch("/api/titles/1", json={"label": "Renamed"}).status_code == 422
    with session_factory() as session:
        assert getattr(session.get(Title, 1), field) == 150
        assert session.query(AuditLog).count() == audits_before
    assert client.patch("/api/titles/1", json={field: 100}).status_code == 200


def test_fixed_increment_is_an_amount_not_a_percentage(api):
    client, _ = api
    response = client.patch("/api/titles/1", json={
        "annual_increment_type": "fixed", "annual_increment_value": 1500,
    })
    assert response.status_code == 200
    assert response.json()["annual_increment_value"] == 1500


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


def _track(target_title_id, base_months=36, target_salary_increase_pct=20):
    return dict(target_title_id=target_title_id, base_months=base_months,
                target_salary_increase_pct=target_salary_increase_pct)


def _new_target(client, **values):
    response = client.post("/api/titles", json=title_payload(**values))
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_tracks_create_preserve_remove_and_audit_shared_target_effect(api):
    import json
    client, factory = api
    target_id = _new_target(client)
    created = client.post("/api/titles", json=title_payload(
        name="L8", label="Trainee", base_salary_min=1000, base_salary_max=2000,
        promotion_track=_track(target_id, 240, 100),
    ))
    assert created.status_code == 201, created.text
    source_id = created.json()["id"]
    track = created.json()["promotion_tracks"][0]
    assert track == dict(id=track["id"], target_title_id=target_id, base_months=240,
                         is_active=True, target_salary_increase_pct=100)
    preserved = client.patch(f"/api/titles/{source_id}", json={"label": "New trainee"})
    assert preserved.status_code == 200
    assert preserved.json()["promotion_tracks"] == [track]
    with factory() as session:
        audit = session.query(AuditLog).filter_by(action="title.create", target_id=source_id).one()
        before, after = json.loads(audit.before_value), json.loads(audit.after_value)
        assert before["shared_target_salary_effect"]["promotion_salary_increase_pct"] == 18
        assert after["shared_target_salary_effect"]["promotion_salary_increase_pct"] == 100
        assert after["shared_target_salary_effect"]["affected_source_title_ids"] == [source_id]
        assert after["promotion_tracks"] == [track]
    removed = client.patch(f"/api/titles/{source_id}", json={"promotion_track": _track(None)})
    assert removed.status_code == 200
    assert removed.json()["promotion_tracks"] == []
    with factory() as session:
        assert session.query(PromotionRule).count() == 0
        assert session.get(Title, target_id).promotion_salary_increase_pct == 100


@pytest.mark.parametrize("target,status", [(2, 404), (1, 422), (99999, 404)])
def test_promotion_target_is_scoped_and_not_self(api, target, status):
    client, factory = api
    response = client.patch("/api/titles/1", json={"promotion_track": _track(target)})
    assert response.status_code == status
    assert "Foreign" not in response.text
    with factory() as session:
        assert session.query(PromotionRule).count() == 0
        assert session.get(Title, 2).promotion_salary_increase_pct == 20
        assert session.query(AuditLog).count() == 0


@pytest.mark.parametrize("track", [_track(1, 0), _track(1, 241), _track(1, 1, 101), None])
def test_track_schema_rejects_bad_duration_increase_and_outer_null(api, track):
    client, _ = api
    assert client.patch("/api/titles/1", json={"promotion_track": track}).status_code == 422


def test_graph_rejects_duplicate_targets_cycles_and_salary_changes(api):
    client, factory = api
    target = _new_target(client)
    assert client.patch("/api/titles/1", json={"promotion_track": _track(target)}).status_code == 200
    second = _new_target(client, name="L8", label="Trainee", base_salary_min=1000, base_salary_max=2000)
    duplicate = client.patch(f"/api/titles/{second}", json={"promotion_track": _track(target)})
    assert duplicate.status_code == 422
    assert "shared" in duplicate.json()["detail"]
    for title_id, values in [(target, {"base_salary_min": 2000, "base_salary_max": 2500}),
                             (1, {"base_salary_max": 4500})]:
        invalid = client.patch(f"/api/titles/{title_id}", json=values)
        assert invalid.status_code == 422
        assert "source salary maximum" in invalid.json()["detail"]
    assert client.patch(f"/api/titles/{target}", json={"currency": "USD"}).status_code == 200
    cycle = client.patch(f"/api/titles/{target}", json={"promotion_track": _track(1)})
    assert cycle.status_code == 422
    assert "cycle" in cycle.json()["detail"]
    with factory() as session:
        assert session.query(PromotionRule).count() == 1
        assert session.get(Title, 1).base_salary_max == 3000
        assert session.get(Title, target).base_salary_max == 4200


def test_other_source_or_target_cannot_have_a_track(api):
    client, _ = api
    other = _new_target(client, name="Other", label="Other", base_salary_min=0, base_salary_max=1)
    assert client.patch("/api/titles/1", json={"promotion_track": _track(other)}).status_code == 422
    assert client.patch(f"/api/titles/{other}", json={"promotion_track": _track(1)}).status_code == 422


def test_ambiguous_existing_tracks_are_preserved_and_explicit_edits_rejected(api):
    client, factory = api
    first = _new_target(client)
    second = _new_target(client, name="L5", label="Senior", base_salary_min=4200, base_salary_max=5000)
    with factory() as session:
        session.add_all([
            PromotionRule(organization_id=1, from_title_id=1, to_title_id=first, base_months=36, is_active=True),
            PromotionRule(organization_id=1, from_title_id=1, to_title_id=second, base_months=24, is_active=False),
        ])
        session.commit()
    listed = next(row for row in client.get("/api/titles").json()["items"] if row["id"] == 1)
    assert len(listed["promotion_tracks"]) == 2
    assert client.patch("/api/titles/1", json={"label": "Entry"}).status_code == 200
    assert client.patch("/api/titles/1", json={"promotion_track": _track(None)}).status_code == 409
    with factory() as session:
        assert session.query(PromotionRule).count() == 2


def test_track_audit_failure_rolls_back_rule_target_bump_and_title(api):
    client, factory = api
    target = _new_target(client)
    def fail_audit(session, flush_context, instances):
        if any(isinstance(row, AuditLog) for row in session.new):
            raise IntegrityError("synthetic audit failure", {}, None)
    event.listen(Session, "before_flush", fail_audit)
    try:
        response = client.patch("/api/titles/1", json={"label": "Changed", "promotion_track": _track(target, 48, 25)})
    finally:
        event.remove(Session, "before_flush", fail_audit)
    assert response.status_code == 409
    with factory() as session:
        assert session.get(Title, 1).label == "Entry Level"
        assert session.get(Title, target).promotion_salary_increase_pct == 18
        assert session.query(PromotionRule).count() == 0
        assert session.query(AuditLog).count() == 1


def test_direct_title_service_rejects_nonadmin_actor(api):
    from src.services.title_service import TitleActor, TitleValidationError, create_title, update_title, delete_title
    _, factory = api
    with factory() as session:
        actor = TitleActor(1, role="hr_officer")
        for operation in [lambda: create_title(session, actor, title_payload()),
                          lambda: update_title(session, actor, 1, {"label": "Changed"}),
                          lambda: delete_title(session, actor, 1)]:
            with pytest.raises(TitleValidationError, match="Only administrators"):
                operation()
        assert session.query(AuditLog).count() == 0


def test_track_update_preserves_rule_identity_and_target_delete_guard(api):
    client, factory = api
    target = _new_target(client)
    first = client.patch("/api/titles/1", json={"promotion_track": _track(target)}).json()["promotion_tracks"][0]
    updated = client.patch("/api/titles/1", json={"promotion_track": _track(target, 12, 0)})
    assert updated.status_code == 200
    assert updated.json()["promotion_tracks"] == [first | {"base_months": 12, "target_salary_increase_pct": 0}]
    assert client.delete(f"/api/titles/{target}").status_code == 409
    with factory() as session:
        assert session.query(PromotionRule).count() == 1


def test_corrupt_cross_tenant_rules_are_hidden_and_configuration_edits_fail_closed(api):
    from src.services.title_service import _target_effect
    client, factory = api
    target = _new_target(client)
    with factory() as session:
        session.add_all([
            PromotionRule(organization_id=1, from_title_id=1, to_title_id=2, base_months=36),
            PromotionRule(organization_id=1, from_title_id=2, to_title_id=target, base_months=36),
        ])
        session.commit()
        effect = _target_effect(session, 1, {"promotion_track": _track(target)})
        assert effect["affected_source_title_ids"] == []
    items = client.get("/api/titles").json()["items"]
    assert all(not row["promotion_tracks"] for row in items)
    invalid = client.patch("/api/titles/1", json={"label": "Changed"})
    assert invalid.status_code == 409
    assert invalid.json() == {"detail": "The promotion configuration contains an unavailable title."}
    with factory() as session:
        assert session.get(Title, 1).label == "Entry Level"
        assert session.get(Title, 2).label == "Foreign Entry Level"
        assert session.query(PromotionRule).count() == 2
        assert session.query(AuditLog).count() == 1
