"""Tenant-scoped organization unit operations shared by application frontends."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Literal, Mapping

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from src.database.models import AuditLog, Employee, OrgUnit, Organization, SystemUser


UNIT_TYPES = ("organization", "division", "department", "unit", "team", "position")
PARENT_BY_TYPE = {
    "organization": None,
    "division": "organization",
    "department": "division",
    "unit": "department",
    "team": "unit",
    "position": "team",
}


class OrgUnitServiceError(Exception):
    """Base class for expected organization unit failures."""


class OrgUnitNotFoundError(OrgUnitServiceError):
    pass


class OrgUnitValidationError(OrgUnitServiceError):
    pass


class OrgUnitConflictError(OrgUnitServiceError):
    pass


@dataclass(frozen=True)
class OrgUnitActor:
    organization_id: int
    user_id: int | None = None
    role: Literal["admin", "hr_officer"] = "admin"


def list_org_units(session: Session, organization_id: int) -> list[dict[str, Any]]:
    units = (
        session.query(OrgUnit)
        .options(joinedload(OrgUnit.head), joinedload(OrgUnit.parent))
        .filter(OrgUnit.organization_id == organization_id)
        .order_by(OrgUnit.name.asc(), OrgUnit.id.asc())
        .all()
    )
    employee_counts = dict(
        session.query(Employee.org_unit_id, func.count(Employee.id))
        .filter(
            Employee.organization_id == organization_id,
            Employee.org_unit_id.is_not(None),
        )
        .group_by(Employee.org_unit_id)
        .all()
    )
    child_counts = dict(
        session.query(OrgUnit.parent_id, func.count(OrgUnit.id))
        .filter(
            OrgUnit.organization_id == organization_id,
            OrgUnit.parent_id.is_not(None),
        )
        .group_by(OrgUnit.parent_id)
        .all()
    )
    result: list[dict[str, Any]] = []
    for unit in units:
        parent = (
            unit.parent
            if unit.parent and unit.parent.organization_id == organization_id
            else None
        )
        head = (
            unit.head
            if unit.head and unit.head.organization_id == organization_id
            else None
        )
        result.append({
            "id": unit.id,
            "name": unit.name,
            "unit_type": unit.unit_type,
            "parent_id": parent.id if parent else None,
            "parent_name": parent.name if parent else None,
            "head_employee_id": head.id if head else None,
            "head_name": head.full_name if head else None,
            "employee_count": employee_counts.get(unit.id, 0),
            "child_count": child_counts.get(unit.id, 0),
            "created_at": unit.created_at,
            "updated_at": unit.updated_at,
        })
    return result


def get_org_unit_options(session: Session, organization_id: int) -> dict[str, Any]:
    units = session.query(OrgUnit).filter(
        OrgUnit.organization_id == organization_id
    ).order_by(OrgUnit.name.asc(), OrgUnit.id.asc()).all()
    employees = session.query(Employee).filter(
        Employee.organization_id == organization_id,
        Employee.status == "active",
    ).order_by(Employee.last_name.asc(), Employee.first_name.asc(), Employee.id.asc()).all()
    return {
        "units": [
            {"id": unit.id, "name": unit.name, "unit_type": unit.unit_type}
            for unit in units
        ],
        "employees": [
            {"id": employee.id, "label": f"{employee.full_name} ({employee.employee_id})"}
            for employee in employees
        ],
    }


def create_org_unit(
    session: Session,
    actor: OrgUnitActor,
    values: Mapping[str, Any],
) -> dict[str, Any]:
    try:
        _require_organization(session, actor.organization_id)
        _validate_actor(session, actor)
        data = dict(values)
        name = _clean_name(data.get("name"))
        unit_type = data.get("unit_type")
        parent = _validate_structure(
            session,
            actor.organization_id,
            unit_type,
            data.get("parent_id"),
        )
        head = _optional_head(
            session, actor.organization_id, data.get("head_employee_id")
        )
        unit = OrgUnit(
            organization_id=actor.organization_id,
            name=name,
            unit_type=unit_type,
            parent_id=parent.id if parent else None,
            head_employee_id=head.id if head else None,
        )
        session.add(unit)
        session.flush()
        _add_audit_entry(
            session,
            actor,
            "org_unit.create",
            unit,
            after=_snapshot(unit),
        )
        session.commit()
        return _get_org_unit_dict(session, actor.organization_id, unit.id)
    except IntegrityError as exc:
        session.rollback()
        raise OrgUnitConflictError("The organization unit conflicts with existing data.") from exc
    except Exception:
        session.rollback()
        raise


def update_org_unit(
    session: Session,
    actor: OrgUnitActor,
    unit_id: int,
    values: Mapping[str, Any],
) -> dict[str, Any]:
    try:
        unit = _get_org_unit(session, actor.organization_id, unit_id)
        _validate_actor(session, actor)
        data = dict(values)
        before = _snapshot(unit)
        name = _clean_name(data.get("name", unit.name))
        unit_type = data.get("unit_type", unit.unit_type)
        parent_id = data.get("parent_id", unit.parent_id)
        parent = _validate_structure(
            session,
            actor.organization_id,
            unit_type,
            parent_id,
            current_unit_id=unit.id,
        )
        if parent and _would_create_cycle(
            session, actor.organization_id, unit.id, parent.id
        ):
            raise OrgUnitValidationError(
                "A unit cannot be placed under itself or one of its child units."
            )
        _validate_children_for_type(
            session, actor.organization_id, unit.id, unit_type
        )
        head_id = data.get("head_employee_id", unit.head_employee_id)
        head = _optional_head(session, actor.organization_id, head_id)
        unit.name = name
        unit.unit_type = unit_type
        unit.parent_id = parent.id if parent else None
        unit.head_employee_id = head.id if head else None
        session.flush()
        _add_audit_entry(
            session,
            actor,
            "org_unit.update",
            unit,
            before=before,
            after=_snapshot(unit),
        )
        session.commit()
        return _get_org_unit_dict(session, actor.organization_id, unit.id)
    except IntegrityError as exc:
        session.rollback()
        raise OrgUnitConflictError("The organization unit conflicts with existing data.") from exc
    except Exception:
        session.rollback()
        raise


def delete_org_unit(session: Session, actor: OrgUnitActor, unit_id: int) -> None:
    try:
        unit = _get_org_unit(session, actor.organization_id, unit_id)
        _validate_actor(session, actor)
        has_children = session.query(OrgUnit.id).filter(
            OrgUnit.organization_id == actor.organization_id,
            OrgUnit.parent_id == unit.id,
        ).first()
        has_employees = session.query(Employee.id).filter(
            Employee.organization_id == actor.organization_id,
            Employee.org_unit_id == unit.id,
        ).first()
        if has_children or has_employees:
            raise OrgUnitConflictError(
                "Reassign child units and employees before deleting this unit."
            )
        before = _snapshot(unit)
        _add_audit_entry(
            session,
            actor,
            "org_unit.delete",
            unit,
            before=before,
        )
        session.delete(unit)
        session.commit()
    except Exception:
        session.rollback()
        raise


def _get_org_unit(session: Session, organization_id: int, unit_id: int) -> OrgUnit:
    unit = session.query(OrgUnit).filter(
        OrgUnit.id == unit_id,
        OrgUnit.organization_id == organization_id,
    ).first()
    if unit is None:
        raise OrgUnitNotFoundError("Organization unit not found.")
    return unit


def _get_org_unit_dict(session: Session, organization_id: int, unit_id: int) -> dict[str, Any]:
    for unit in list_org_units(session, organization_id):
        if unit["id"] == unit_id:
            return unit
    raise OrgUnitNotFoundError("Organization unit not found.")


def _validate_structure(
    session: Session,
    organization_id: int,
    unit_type: str | None,
    parent_id: int | None,
    *,
    current_unit_id: int | None = None,
) -> OrgUnit | None:
    if unit_type not in UNIT_TYPES:
        raise OrgUnitValidationError("Select a valid organization unit type.")
    if unit_type == "organization":
        existing = session.query(OrgUnit.id).filter(
            OrgUnit.organization_id == organization_id,
            OrgUnit.unit_type == "organization",
            OrgUnit.id != current_unit_id,
        ).first()
        if existing:
            raise OrgUnitConflictError("Only one organization root can exist.")
        if parent_id is not None:
            raise OrgUnitValidationError("An organization must be the root unit.")
        return None
    required_parent_type = PARENT_BY_TYPE[unit_type]
    if parent_id is None:
        raise OrgUnitValidationError(
            f"A {unit_type} must be placed under a {required_parent_type}."
        )
    parent = _get_org_unit(session, organization_id, parent_id)
    if parent.unit_type != required_parent_type:
        raise OrgUnitValidationError(
            f"A {unit_type} must be placed under a {required_parent_type}."
        )
    return parent


def _validate_children_for_type(
    session: Session,
    organization_id: int,
    unit_id: int,
    unit_type: str,
) -> None:
    children = session.query(OrgUnit.unit_type).filter(
        OrgUnit.organization_id == organization_id,
        OrgUnit.parent_id == unit_id,
    ).all()
    incompatible = [
        child_type for (child_type,) in children
        if PARENT_BY_TYPE.get(child_type) != unit_type
    ]
    if incompatible:
        raise OrgUnitValidationError(
            "Move or edit child units before changing this unit type."
        )


def _would_create_cycle(
    session: Session,
    organization_id: int,
    unit_id: int,
    parent_id: int,
) -> bool:
    current_id: int | None = parent_id
    visited: set[int] = set()
    while current_id is not None:
        if current_id == unit_id or current_id in visited:
            return True
        visited.add(current_id)
        parent = session.query(OrgUnit).filter(
            OrgUnit.id == current_id,
            OrgUnit.organization_id == organization_id,
        ).first()
        current_id = parent.parent_id if parent else None
    return False


def _optional_head(
    session: Session, organization_id: int, employee_id: int | None
) -> Employee | None:
    if employee_id is None:
        return None
    employee = session.query(Employee).filter(
        Employee.id == employee_id,
        Employee.organization_id == organization_id,
    ).first()
    if employee is None:
        raise OrgUnitValidationError("Unit head is not available in this organization.")
    if employee.status != "active":
        raise OrgUnitValidationError("Unit head must be an active employee.")
    return employee


def _clean_name(value: Any) -> str:
    name = str(value or "").strip()
    if not name:
        raise OrgUnitValidationError("Organization unit name is required.")
    if len(name) > 255:
        raise OrgUnitValidationError("Organization unit name is too long.")
    return name


def _require_organization(session: Session, organization_id: int) -> None:
    if session.query(Organization.id).filter(Organization.id == organization_id).first() is None:
        raise OrgUnitValidationError("Organization context is not valid.")


def _validate_actor(session: Session, actor: OrgUnitActor) -> SystemUser | None:
    if actor.user_id is None:
        return None
    user = session.query(SystemUser).filter(
        SystemUser.id == actor.user_id,
        SystemUser.organization_id == actor.organization_id,
        SystemUser.role == actor.role,
        SystemUser.is_active.is_(True),
    ).first()
    if user is None:
        raise OrgUnitValidationError("The acting user is not valid for this organization.")
    return user


def _add_audit_entry(
    session: Session,
    actor: OrgUnitActor,
    action: str,
    unit: OrgUnit,
    *,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
) -> None:
    user = _validate_actor(session, actor)
    verb = {"org_unit.create": "created", "org_unit.update": "updated", "org_unit.delete": "deleted"}[action]
    session.add(AuditLog(
        organization_id=actor.organization_id,
        performed_by_id=user.id if user else None,
        performed_by_username=user.username if user else None,
        performed_by_name=user.full_name if user else None,
        action=action,
        target_table="org_unit",
        target_id=unit.id,
        description=f"Organization unit {verb}: {unit.name} ({unit.unit_type})",
        before_value=json.dumps(before, sort_keys=True) if before is not None else None,
        after_value=json.dumps(after, sort_keys=True) if after is not None else None,
    ))


def _snapshot(unit: OrgUnit) -> dict[str, Any]:
    return {
        "name": unit.name,
        "unit_type": unit.unit_type,
        "parent_id": unit.parent_id,
        "head_employee_id": unit.head_employee_id,
    }
