"""Organization unit API structure, tenancy, and audit tests."""

from collections.abc import Iterator
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.context import OrganizationContext, get_authorized_session, get_organization_context
from app.main import create_app
from src.database.models import AuditLog, Base, Employee, Organization, OrgUnit, SystemUser, Title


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
            ),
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
            OrgUnit(id=90, organization_id=2, name="Foreign Root", unit_type="organization"),
            Employee(
                id=10,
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
            ),
            Employee(
                id=20,
                organization_id=2,
                employee_id="EMP-0001",
                first_name="Other",
                last_name="Tenant",
                degree="BSc",
                position="Engineer",
                join_date=datetime(2024, 1, 1),
                base_salary=2500,
                status="active",
                title_id=2,
                org_unit_id=90,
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


def create_unit(client: TestClient, name: str, unit_type: str, parent_id=None, head_employee_id=None):
    return client.post(
        "/api/org-units",
        json={
            "name": name,
            "unit_type": unit_type,
            "parent_id": parent_id,
            "head_employee_id": head_employee_id,
        },
    )


def test_create_list_and_options_are_tenant_scoped(api):
    client, _ = api
    root = create_unit(client, "MyHR", "organization", head_employee_id=10)
    assert root.status_code == 201
    division = create_unit(client, "Engineering", "division", root.json()["id"])
    assert division.status_code == 201

    listed = client.get("/api/org-units")
    assert listed.status_code == 200
    assert listed.json()["total"] == 2
    assert {item["name"] for item in listed.json()["items"]} == {"MyHR", "Engineering"}
    assert division.json()["parent_name"] == "MyHR"
    assert root.json()["head_name"] == "Ada Lovelace"
    assert "Foreign Root" not in str(listed.json())

    options = client.get("/api/org-units/options").json()
    assert [employee["id"] for employee in options["employees"]] == [10]
    assert "Other Tenant" not in str(options)


def test_structure_parent_head_and_single_root_are_enforced(api):
    client, _ = api
    root = create_unit(client, "MyHR", "organization").json()

    duplicate_root = create_unit(client, "Second Root", "organization")
    assert duplicate_root.status_code == 409
    missing_parent = create_unit(client, "Engineering", "division")
    assert missing_parent.status_code == 422
    wrong_parent = create_unit(client, "Platform", "department", root["id"])
    assert wrong_parent.status_code == 422
    foreign_parent = create_unit(client, "Foreign Child", "division", 90)
    assert foreign_parent.status_code == 404
    foreign_head = create_unit(client, "Engineering", "division", root["id"], 20)
    assert foreign_head.status_code == 422


def test_inactive_head_is_rejected_without_partial_audit(api):
    client, session_factory = api
    with session_factory() as session:
        session.query(Employee).filter_by(id=10).update({"status": "inactive"})
        session.commit()

    rejected = create_unit(client, "MyHR", "organization", head_employee_id=10)
    assert rejected.status_code == 422
    with session_factory() as session:
        assert session.query(OrgUnit).filter_by(organization_id=1).count() == 0
        assert session.query(AuditLog).filter_by(organization_id=1).count() == 0


def test_malformed_cross_tenant_links_are_not_exposed(api):
    client, session_factory = api
    with session_factory() as session:
        session.add(
            OrgUnit(
                organization_id=1,
                name="Malformed Local Unit",
                unit_type="division",
                parent_id=90,
                head_employee_id=20,
            )
        )
        session.commit()

    item = next(
        row
        for row in client.get("/api/org-units").json()["items"]
        if row["name"] == "Malformed Local Unit"
    )
    assert item["parent_id"] is None
    assert item["parent_name"] is None
    assert item["head_employee_id"] is None
    assert item["head_name"] is None
    assert "Foreign Root" not in str(item)
    assert "Other Tenant" not in str(item)


def test_update_rejects_cycles_and_incompatible_child_structure(api):
    client, _ = api
    root = create_unit(client, "MyHR", "organization").json()
    division = create_unit(client, "Engineering", "division", root["id"]).json()
    department = create_unit(client, "Platform", "department", division["id"]).json()

    cycle = client.patch(
        f"/api/org-units/{division['id']}",
        json={"unit_type": "unit", "parent_id": department["id"]},
    )
    assert cycle.status_code == 422
    assert cycle.json() == {
        "detail": "A unit cannot be placed under itself or one of its child units."
    }

    incompatible = client.patch(
        f"/api/org-units/{division['id']}",
        json={"unit_type": "team"},
    )
    assert incompatible.status_code == 422
    unchanged = {item["id"]: item for item in client.get("/api/org-units").json()["items"]}
    assert unchanged[division["id"]]["unit_type"] == "division"
    assert unchanged[department["id"]]["parent_id"] == division["id"]


def test_delete_requires_an_empty_unit_and_records_mutations(api):
    client, session_factory = api
    root = create_unit(client, "MyHR", "organization").json()
    division = create_unit(client, "Engineering", "division", root["id"]).json()

    blocked = client.delete(f"/api/org-units/{root['id']}")
    assert blocked.status_code == 409
    renamed = client.patch(
        f"/api/org-units/{division['id']}",
        json={"name": "Product Engineering"},
    )
    assert renamed.status_code == 200
    deleted = client.delete(f"/api/org-units/{division['id']}")
    assert deleted.status_code == 204

    with session_factory() as session:
        actions = [row.action for row in session.query(AuditLog).order_by(AuditLog.id).all()]
        assert actions == ["org_unit.create", "org_unit.create", "org_unit.update", "org_unit.delete"]
        assert session.query(OrgUnit).filter(OrgUnit.id == division["id"]).first() is None


def test_payload_cannot_supply_tenant_and_foreign_ids_are_hidden(api):
    client, _ = api
    injected = client.post(
        "/api/org-units",
        json={"name": "Injected", "unit_type": "organization", "organization_id": 2},
    )
    assert injected.status_code == 422
    assert client.patch("/api/org-units/90", json={"name": "Changed"}).status_code == 404
    assert client.delete("/api/org-units/90").status_code == 404
