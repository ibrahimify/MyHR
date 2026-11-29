"""Tenant-scoped job title operations shared by application frontends."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Any, Literal, Mapping

from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.database.models import (
    AuditLog,
    Employee,
    Organization,
    PromotionHistory,
    PromotionRule,
    SystemUser,
    Title,
)


DEGREE_REQUIREMENTS = ("any", "BSc", "MSc", "PhD")
INCREMENT_TYPES = ("percentage", "fixed")


class TitleServiceError(Exception):
    """Base class for expected title failures."""


class TitleNotFoundError(TitleServiceError):
    pass


class TitleValidationError(TitleServiceError):
    pass


class TitleConflictError(TitleServiceError):
    pass


@dataclass(frozen=True)
class TitleActor:
    organization_id: int
    user_id: int | None = None
    role: Literal["admin", "hr_officer"] = "admin"


def list_titles(session: Session, organization_id: int) -> list[dict[str, Any]]:
    titles = session.query(Title).filter(
        Title.organization_id == organization_id
    ).all()
    title_ids = [title.id for title in titles]
    if not title_ids:
        return []

    employee_counts = _counts(
        session,
        Employee.title_id,
        Employee.organization_id == organization_id,
        Employee.title_id.in_(title_ids),
    )
    incoming_counts = _counts(
        session,
        PromotionRule.to_title_id,
        PromotionRule.organization_id == organization_id,
        PromotionRule.to_title_id.in_(title_ids),
    )
    outgoing_counts = _counts(
        session,
        PromotionRule.from_title_id,
        PromotionRule.organization_id == organization_id,
        PromotionRule.from_title_id.in_(title_ids),
    )
    history_counts = dict(
        session.query(PromotionHistory.from_title_id, func.count(PromotionHistory.id))
        .filter(
            PromotionHistory.organization_id == organization_id,
            PromotionHistory.from_title_id.in_(title_ids),
        )
        .group_by(PromotionHistory.from_title_id)
        .all()
    )
    for title_id, count in (
        session.query(PromotionHistory.to_title_id, func.count(PromotionHistory.id))
        .filter(
            PromotionHistory.organization_id == organization_id,
            PromotionHistory.to_title_id.in_(title_ids),
        )
        .group_by(PromotionHistory.to_title_id)
        .all()
    ):
        history_counts[title_id] = history_counts.get(title_id, 0) + count

    items = [
        _serialize_title(
            title,
            employee_count=employee_counts.get(title.id, 0),
            incoming_rule_count=incoming_counts.get(title.id, 0),
            outgoing_rule_count=outgoing_counts.get(title.id, 0),
            promotion_history_count=history_counts.get(title.id, 0),
        )
        for title in titles
    ]
    return sorted(items, key=lambda item: _title_sort_key(item["name"], item["id"]))


def create_title(
    session: Session,
    actor: TitleActor,
    values: Mapping[str, Any],
) -> dict[str, Any]:
    try:
        _require_organization(session, actor.organization_id)
        _validate_actor(session, actor)
        data = _validated_values(values)
        _require_unique_identity(
            session,
            actor.organization_id,
            data["name"],
            data["label"],
        )
        title = Title(organization_id=actor.organization_id, **data)
        session.add(title)
        session.flush()
        _add_audit_entry(session, actor, "title.create", title, after=_snapshot(title))
        session.commit()
        return _get_title_dict(session, actor.organization_id, title.id)
    except IntegrityError as exc:
        session.rollback()
        raise TitleConflictError("The title conflicts with existing data.") from exc
    except Exception:
        session.rollback()
        raise


def update_title(
    session: Session,
    actor: TitleActor,
    title_id: int,
    values: Mapping[str, Any],
) -> dict[str, Any]:
    try:
        title = _get_title(session, actor.organization_id, title_id)
        _validate_actor(session, actor)
        before = _snapshot(title)
        current = before | dict(values)
        data = _validated_values(current)
        if title.name == "Other" and data["name"] != "Other":
            raise TitleConflictError("The fallback title cannot be renamed.")
        _require_unique_identity(
            session,
            actor.organization_id,
            data["name"],
            data["label"],
            current_title_id=title.id,
        )
        for field, value in data.items():
            setattr(title, field, value)
        session.flush()
        _add_audit_entry(
            session,
            actor,
            "title.update",
            title,
            before=before,
            after=_snapshot(title),
        )
        session.commit()
        return _get_title_dict(session, actor.organization_id, title.id)
    except IntegrityError as exc:
        session.rollback()
        raise TitleConflictError("The title conflicts with existing data.") from exc
    except Exception:
        session.rollback()
        raise


def delete_title(session: Session, actor: TitleActor, title_id: int) -> None:
    try:
        title = _get_title(session, actor.organization_id, title_id)
        _validate_actor(session, actor)
        if title.name == "Other":
            raise TitleConflictError("The fallback title cannot be deleted.")
        used_by_employee = session.query(Employee.id).filter(
            Employee.organization_id == actor.organization_id,
            Employee.title_id == title.id,
        ).first()
        used_by_rule = session.query(PromotionRule.id).filter(
            PromotionRule.organization_id == actor.organization_id,
            or_(
                PromotionRule.from_title_id == title.id,
                PromotionRule.to_title_id == title.id,
            ),
        ).first()
        used_by_history = session.query(PromotionHistory.id).filter(
            PromotionHistory.organization_id == actor.organization_id,
            or_(
                PromotionHistory.from_title_id == title.id,
                PromotionHistory.to_title_id == title.id,
            ),
        ).first()
        if used_by_employee or used_by_rule or used_by_history:
            raise TitleConflictError(
                "Reassign employees and remove progression dependencies before deleting this title."
            )
        before = _snapshot(title)
        _add_audit_entry(session, actor, "title.delete", title, before=before)
        session.delete(title)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise TitleConflictError("The title conflicts with existing data.") from exc
    except Exception:
        session.rollback()
        raise


def _counts(session: Session, group_column, *filters) -> dict[int, int]:
    return dict(
        session.query(group_column, func.count())
        .filter(*filters)
        .group_by(group_column)
        .all()
    )


def _get_title(session: Session, organization_id: int, title_id: int) -> Title:
    title = session.query(Title).filter(
        Title.id == title_id,
        Title.organization_id == organization_id,
    ).first()
    if title is None:
        raise TitleNotFoundError("Title not found.")
    return title


def _get_title_dict(session: Session, organization_id: int, title_id: int) -> dict[str, Any]:
    for title in list_titles(session, organization_id):
        if title["id"] == title_id:
            return title
    raise TitleNotFoundError("Title not found.")


def _validated_values(values: Mapping[str, Any]) -> dict[str, Any]:
    name = _clean_text(values.get("name"), "Title name", 50)
    label = _clean_text(values.get("label"), "Display label", 100)
    if name.lower() == "other" and name != "Other":
        raise TitleValidationError('The reserved fallback title must be named "Other".')
    degree = values.get("degree_requirement")
    if degree not in DEGREE_REQUIREMENTS:
        raise TitleValidationError("Select a valid degree requirement.")
    currency = _clean_text(values.get("currency"), "Currency", 10).upper()
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise TitleValidationError("Currency must be a three-letter code.")
    increment_type = values.get("annual_increment_type")
    if increment_type not in INCREMENT_TYPES:
        raise TitleValidationError("Select a valid annual increment type.")
    minimum = _number(values.get("base_salary_min"), "Minimum salary", minimum=0)
    maximum = _number(values.get("base_salary_max"), "Maximum salary", minimum=0)
    if minimum > maximum:
        raise TitleValidationError("Minimum salary cannot exceed maximum salary.")
    increment = _number(values.get("annual_increment_value"), "Annual increment", minimum=0)
    promotion_increase = _number(
        values.get("promotion_salary_increase_pct"),
        "Promotion salary increase",
        minimum=0,
        maximum=1000,
    )
    if maximum <= 0 or minimum > maximum:
        raise TitleValidationError("Maximum salary must be positive and not below minimum salary.")
    if increment_type == "percentage" and increment > 1000:
        raise TitleValidationError("Percentage increments cannot exceed 1000%.")
    return {
        "name": name,
        "label": label,
        "degree_requirement": degree,
        "base_salary_min": minimum,
        "base_salary_max": maximum,
        "currency": currency,
        "annual_increment_type": increment_type,
        "annual_increment_value": increment,
        "promotion_salary_increase_pct": promotion_increase,
    }


def _clean_text(value: Any, label: str, maximum: int) -> str:
    result = str(value or "").strip()
    if not result:
        raise TitleValidationError(f"{label} is required.")
    if len(result) > maximum:
        raise TitleValidationError(f"{label} is too long.")
    return result


def _number(value: Any, label: str, *, minimum: float, maximum: float | None = None) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise TitleValidationError(f"{label} must be a number.") from exc
    if not math.isfinite(result) or result < minimum or (maximum is not None and result > maximum):
        raise TitleValidationError(f"{label} is outside the allowed range.")
    return result


def _require_unique_identity(
    session: Session,
    organization_id: int,
    name: str,
    label: str,
    *,
    current_title_id: int | None = None,
) -> None:
    # Serialize web identity changes within a tenant before checking names and
    # labels. PostgreSQL's case-sensitive name constraint alone is insufficient.
    session.query(Organization.id).filter(
        Organization.id == organization_id
    ).with_for_update().one()
    conflict = session.query(Title).filter(
        Title.organization_id == organization_id,
        Title.id != current_title_id,
        or_(
            func.lower(Title.name) == name.lower(),
            func.lower(Title.label) == label.lower(),
        ),
    ).first()
    if conflict:
        field = "name" if conflict.name.lower() == name.lower() else "display label"
        raise TitleConflictError(f"A title with this {field} already exists.")


def _require_organization(session: Session, organization_id: int) -> None:
    if session.query(Organization.id).filter(Organization.id == organization_id).first() is None:
        raise TitleValidationError("Organization context is not valid.")


def _validate_actor(session: Session, actor: TitleActor) -> SystemUser | None:
    if actor.user_id is None:
        return None
    user = session.query(SystemUser).filter(
        SystemUser.id == actor.user_id,
        SystemUser.organization_id == actor.organization_id,
        SystemUser.role == actor.role,
        SystemUser.is_active.is_(True),
    ).first()
    if user is None:
        raise TitleValidationError("The acting user is not valid for this organization.")
    return user


def _add_audit_entry(
    session: Session,
    actor: TitleActor,
    action: str,
    title: Title,
    *,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
) -> None:
    user = _validate_actor(session, actor)
    verb = {"title.create": "created", "title.update": "updated", "title.delete": "deleted"}[action]
    session.add(AuditLog(
        organization_id=actor.organization_id,
        performed_by_id=user.id if user else None,
        performed_by_username=user.username if user else None,
        performed_by_name=user.full_name if user else None,
        action=action,
        target_table="title",
        target_id=title.id,
        description=f"Job title {verb}: {title.name} ({title.label})",
        before_value=json.dumps(before, sort_keys=True) if before is not None else None,
        after_value=json.dumps(after, sort_keys=True) if after is not None else None,
    ))


def _snapshot(title: Title) -> dict[str, Any]:
    return {
        "name": title.name,
        "label": title.label,
        "degree_requirement": title.degree_requirement,
        "base_salary_min": title.base_salary_min,
        "base_salary_max": title.base_salary_max,
        "currency": title.currency,
        "annual_increment_type": title.annual_increment_type,
        "annual_increment_value": title.annual_increment_value,
        "promotion_salary_increase_pct": title.promotion_salary_increase_pct,
    }


def _serialize_title(title: Title, **counts: int) -> dict[str, Any]:
    dependencies = sum(counts.values())
    return {
        "id": title.id,
        **_snapshot(title),
        **counts,
        "can_delete": title.name != "Other" and dependencies == 0,
        "created_at": title.created_at,
        "updated_at": title.updated_at,
    }


def _title_sort_key(name: str, title_id: int) -> tuple[Any, ...]:
    match = re.fullmatch(r"L(\d+)", name.strip(), flags=re.IGNORECASE)
    if match:
        return (0, int(match.group(1)), title_id)
    if name == "Other":
        return (2, name.casefold(), title_id)
    return (1, name.casefold(), title_id)
