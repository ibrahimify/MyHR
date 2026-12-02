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
    ).populate_existing().all()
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

    tracks = _promotion_tracks(session, organization_id)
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
    for item in items:
        item["promotion_tracks"] = tracks.get(item["id"], [])
    return sorted(items, key=lambda item: _title_sort_key(item["name"], item["id"]))


def create_title(
    session: Session,
    actor: TitleActor,
    values: Mapping[str, Any],
) -> dict[str, Any]:
    try:
        _validate_actor(session, actor)
        _lock_organization(session, actor.organization_id)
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
        target_before = _target_effect(session, actor.organization_id, values)
        _apply_promotion_track(session, actor.organization_id, title, values)
        _validate_promotion_graph(session, actor.organization_id)
        after = _configuration_snapshot(session, title)
        before = None
        if target_before is not None:
            before = {"shared_target_salary_effect": target_before}
            after["shared_target_salary_effect"] = _target_effect(session, actor.organization_id, values)
        _add_audit_entry(session, actor, "title.create", title, before=before, after=after)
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
        _validate_actor(session, actor)
        _lock_organization(session, actor.organization_id)
        title = _get_title(session, actor.organization_id, title_id)
        before = _configuration_snapshot(session, title)
        target_before = _target_effect(session, actor.organization_id, values)
        current = _snapshot(title) | dict(values)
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
        _apply_promotion_track(session, actor.organization_id, title, values)
        _validate_promotion_graph(session, actor.organization_id)
        after = _configuration_snapshot(session, title)
        if target_before is not None:
            before["shared_target_salary_effect"] = target_before
            after["shared_target_salary_effect"] = _target_effect(session, actor.organization_id, values)
        _add_audit_entry(
            session,
            actor,
            "title.update",
            title,
            before=before,
            after=after,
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
        _validate_actor(session, actor)
        _lock_organization(session, actor.organization_id)
        title = _get_title(session, actor.organization_id, title_id)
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
    ).populate_existing().first()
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
    # Callers hold the tenant configuration lock before checking identity.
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
    if actor.role != "admin":
        raise TitleValidationError("Only administrators can manage job titles.")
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

def _lock_organization(session: Session, organization_id: int) -> None:
    # The same tenant lock is acquired first by progression approvals/rule edits.
    # Keep graph validation, target salary effects and audit in this transaction.
    if session.query(Organization.id).filter(
        Organization.id == organization_id
    ).with_for_update().first() is None:
        raise TitleValidationError("Organization context is not valid.")


def _promotion_tracks(session: Session, organization_id: int) -> dict[int, list[dict[str, Any]]]:
    tracks: dict[int, list[dict[str, Any]]] = {}
    rows = session.query(PromotionRule, Title).join(
        Title, Title.id == PromotionRule.to_title_id
    ).filter(
        PromotionRule.organization_id == organization_id,
        Title.organization_id == organization_id,
        PromotionRule.from_title_id.in_(session.query(Title.id).filter(Title.organization_id == organization_id)),
    ).order_by(PromotionRule.id).populate_existing().all()
    for rule, target in rows:
        tracks.setdefault(rule.from_title_id, []).append({
            "id": rule.id, "target_title_id": target.id,
            "base_months": rule.base_months, "is_active": bool(rule.is_active),
            "target_salary_increase_pct": target.promotion_salary_increase_pct,
        })
    return tracks


def _configuration_snapshot(session: Session, title: Title) -> dict[str, Any]:
    return _snapshot(title) | {
        "promotion_tracks": _promotion_tracks(session, title.organization_id).get(title.id, []),
    }


def _track_input(values: Mapping[str, Any]) -> Mapping[str, Any] | None:
    if "promotion_track" not in values:
        return None
    track = values["promotion_track"]
    if not isinstance(track, Mapping):
        raise TitleValidationError("Promotion track must be an object.")
    if set(track) != {"target_title_id", "base_months", "target_salary_increase_pct"}:
        raise TitleValidationError("Promotion track requires target, duration and target salary increase.")
    target_id = track.get("target_title_id")
    if target_id is not None and (type(target_id) is not int or target_id <= 0):
        raise TitleValidationError("Select a valid promotion target.")
    months = track.get("base_months")
    if type(months) is not int or not 1 <= months <= 240:
        raise TitleValidationError("Promotion duration must be 1-240 months.")
    _number(track.get("target_salary_increase_pct"), "Target promotion salary increase", minimum=0, maximum=100)
    return track


def _target_effect(session: Session, organization_id: int, values: Mapping[str, Any]) -> dict[str, Any] | None:
    track = _track_input(values)
    if track is None or track.get("target_title_id") is None:
        return None
    target = _get_title(session, organization_id, track["target_title_id"])
    sources = session.query(PromotionRule.from_title_id).filter(
        PromotionRule.organization_id == organization_id,
        PromotionRule.to_title_id == target.id,
        PromotionRule.from_title_id.in_(session.query(Title.id).filter(Title.organization_id == organization_id)),
    ).order_by(PromotionRule.from_title_id).all()
    return {
        "target_title_id": target.id,
        "promotion_salary_increase_pct": target.promotion_salary_increase_pct,
        "affected_source_title_ids": [source for (source,) in sources],
    }


def _apply_promotion_track(session: Session, organization_id: int, title: Title, values: Mapping[str, Any]) -> None:
    track = _track_input(values)
    if track is None:
        return
    rules = session.query(PromotionRule).filter(
        PromotionRule.organization_id == organization_id,
        PromotionRule.from_title_id == title.id,
    ).order_by(PromotionRule.id).populate_existing().all()
    if len(rules) > 1:
        raise TitleConflictError("Resolve the ambiguous promotion rules before editing this track.")
    target_id = track["target_title_id"]
    if target_id is None:
        for rule in rules:
            session.delete(rule)
        session.flush()
        return
    target = _get_title(session, organization_id, target_id)
    if title.name == "Other" or target.name == "Other":
        raise TitleValidationError("The fallback title cannot be a promotion source or target.")
    if title.id == target.id:
        raise TitleValidationError("A title cannot promote to itself.")
    if rules:
        rule = rules[0]
        rule.to_title_id = target.id
        rule.base_months = track["base_months"]
        rule.is_active = True
    else:
        session.add(PromotionRule(
            organization_id=organization_id, from_title_id=title.id,
            to_title_id=target.id, base_months=track["base_months"], is_active=True,
        ))
    target.promotion_salary_increase_pct = float(track["target_salary_increase_pct"])
    session.flush()


def _validate_promotion_graph(session: Session, organization_id: int) -> None:
    titles = {title.id: title for title in session.query(Title).filter(
        Title.organization_id == organization_id
    ).populate_existing().all()}
    rules = session.query(PromotionRule).filter(
        PromotionRule.organization_id == organization_id,
        PromotionRule.is_active.is_(True),
    ).order_by(PromotionRule.id).populate_existing().all()
    mapping: dict[int, int] = {}
    targets: set[int] = set()
    for rule in rules:
        source, target = titles.get(rule.from_title_id), titles.get(rule.to_title_id)
        if source is None or target is None:
            raise TitleConflictError("The promotion configuration contains an unavailable title.")
        if source.id in mapping:
            raise TitleConflictError("Resolve the ambiguous promotion rules before editing title configuration.")
        if source.name == "Other" or target.name == "Other" or source.id == target.id:
            raise TitleValidationError("The promotion configuration has an invalid source or target.")
        if target.id in targets:
            raise TitleValidationError("A promotion target cannot be shared by multiple source titles.")
        mapping[source.id] = target.id
        targets.add(target.id)
        if source.currency.upper() == target.currency.upper() and source.base_salary_max >= target.base_salary_max:
            raise TitleValidationError("The source salary maximum must be below the target salary maximum for the same currency.")
    for start in mapping:
        visited: set[int] = set()
        current = start
        while current in mapping:
            if current in visited:
                raise TitleValidationError("Promotion tracks cannot contain a cycle.")
            visited.add(current)
            current = mapping[current]
