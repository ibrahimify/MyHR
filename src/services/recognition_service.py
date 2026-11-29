"""Shared tenant-scoped commendation and sanction workflows.

Mutations and audit snapshots commit together. Recipient locks serialize the
per-role commendation limit; references use the existing atomic counters.
"""
from dataclasses import dataclass
import json

from src.core.time import utc_now
from src.database.models import Employee, SystemUser, Commendation, CommendationEmployee, Sanction, PromotionHistory
from src.database.connection import generate_commendation_ref, generate_sanction_ref, is_other_employee, log_action


class RecognitionError(Exception):
    status = 422


class RecognitionNotFound(RecognitionError):
    status = 404


class RecognitionConflict(RecognitionError):
    status = 409


@dataclass(frozen=True)
class RecognitionActor:
    organization_id: int
    user_id: int
    role: str = "admin"


def _actor(session, actor):
    user = session.query(SystemUser).filter_by(id=actor.user_id, organization_id=actor.organization_id,
                                             role=actor.role, is_active=True).first()
    if user is None or actor.role not in ("admin", "hr_officer"):
        raise RecognitionError("The acting user is not valid for this organization.")
    return user


def _employee(session, organization_id, employee_id):
    employee = session.query(Employee).filter_by(id=employee_id, organization_id=organization_id).with_for_update().first()
    if employee is None or employee.status != "active" or is_other_employee(employee):
        raise RecognitionError("Select an active eligible employee from this organization.")
    return employee


def _count(session, employee):
    promotion = session.query(PromotionHistory).filter_by(employee_id=employee.id,
        organization_id=employee.organization_id).order_by(PromotionHistory.promoted_at.desc()).first()
    start = promotion.promoted_at if promotion else employee.join_date
    return session.query(Commendation).join(CommendationEmployee).filter(
        CommendationEmployee.employee_id == employee.id,
        Commendation.organization_id == employee.organization_id, Commendation.issued_at > start).count()


def employee_options(session, organization_id):
    employees = session.query(Employee).filter_by(organization_id=organization_id, status="active").order_by(Employee.id).all()
    return [{"id": e.id, "name": e.full_name, "employee_id": e.employee_id,
             "commendation_count": _count(session, e)} for e in employees if not is_other_employee(e)]


def _text(value, label, maximum):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
        raise RecognitionError(f"{label} is required and must be at most {maximum} characters.")
    return value.strip()


def _snapshot(row):
    if isinstance(row, Commendation):
        return {"id": row.id, "reference": row.commendation_ref, "title": row.title,
                "description": row.description, "category": row.category, "months_impact": row.months_impact,
                "is_team_award": row.is_team_award, "employee_ids": sorted(e.id for e in row.employees
                    if e.organization_id == row.organization_id), "issued_by_id": row.issued_by_id,
                "issued_at": row.issued_at.isoformat()}
    return {"id": row.id, "reference": row.sanction_ref, "employee_id": row.employee_id,
            "sanction_type": row.sanction_type, "reason": row.reason, "delay_months": row.delay_months,
            "is_resolved": row.is_resolved, "resolved_at": row.resolved_at.isoformat() if row.resolved_at else None,
            "issued_by_id": row.issued_by_id, "issued_at": row.issued_at.isoformat()}


def _audit(session, actor, row, action, before=None):
    after = _snapshot(row)
    if isinstance(row, Commendation):
        names = ", ".join(e.full_name for e in row.employees if e.organization_id == actor.organization_id)
        description = (f"Commendation issued [{row.commendation_ref}]: '{row.title}' "
                       f"(Cat {row.category}, {row.months_impact}mo) to {names}")
    elif action == "sanction.issue":
        description = (f"Sanction issued [{row.sanction_ref}]: {row.sanction_type} "
                       f"to {row.employee.full_name} (+{row.delay_months} months)")
    else:
        description = f"Sanction {row.sanction_ref} marked as resolved for {row.employee.full_name}"
    log_action(session, action=action, performed_by_id=actor.user_id, target_table=row.__tablename__,
               target_id=row.id, description=description,
               before_value=json.dumps(before, sort_keys=True) if before else None,
               after_value=json.dumps(after, sort_keys=True), organization_id=actor.organization_id)


def list_records(session, organization_id, kind):
    model = Commendation if kind == "commendations" else Sanction
    rows = session.query(model).filter_by(organization_id=organization_id).order_by(model.issued_at.desc(), model.id.desc()).all()
    result = []
    for row in rows:
        data = _snapshot(row)
        employees = row.employees if kind == "commendations" else [row.employee]
        data["recipients"] = [e.full_name for e in employees if e.organization_id == organization_id]
        result.append(data)
    return result


def issue_commendation(session, actor, values):
    try:
        _actor(session, actor)
        title = _text(values.get("title"), "Title", 255)
        description = _text(values.get("description"), "Description", 10000)
        category = values.get("category")
        if type(category) is not int or category not in (1, 2, 3):
            raise RecognitionError("Select category 1, 2 or 3.")
        ids = values.get("employee_ids")
        if not isinstance(ids, list) or not ids or len(ids) > 500 or any(type(i) is not int or i < 1 for i in ids):
            raise RecognitionError("Select between 1 and 500 employees.")
        if len(set(ids)) != len(ids):
            raise RecognitionError("Select each employee only once.")
        employees = [_employee(session, actor.organization_id, i) for i in sorted(ids)]
        eligible = [e for e in employees if _count(session, e) < 3]
        skipped = [e.full_name for e in employees if e not in eligible]
        if not eligible:
            raise RecognitionConflict("Selected employees have reached the three commendations per role limit.")
        row = Commendation(organization_id=actor.organization_id,
            commendation_ref=generate_commendation_ref(session, actor.organization_id), title=title,
            description=description, category=category, months_impact={1:-1, 2:-3, 3:-6}[category],
            is_team_award=len(eligible) > 1, issued_by_id=actor.user_id, employees=eligible)
        session.add(row)
        session.flush()
        _audit(session, actor, row, "commendation.issue")
        result = _snapshot(row) | {"skipped": skipped}
        session.commit()
        return result
    except Exception:
        session.rollback()
        raise


def issue_sanction(session, actor, values):
    try:
        _actor(session, actor)
        employee = _employee(session, actor.organization_id, values.get("employee_id"))
        sanction_type = values.get("sanction_type")
        if sanction_type not in ("verbal_warning", "written_warning", "suspension", "final_warning"):
            raise RecognitionError("Select a valid sanction type.")
        delay = values.get("delay_months")
        if type(delay) is not int or not 1 <= delay <= 12:
            raise RecognitionError("Promotion delay must be between 1 and 12 months.")
        row = Sanction(organization_id=actor.organization_id,
            sanction_ref=generate_sanction_ref(session, actor.organization_id), employee_id=employee.id,
            sanction_type=sanction_type, reason=_text(values.get("reason"), "Reason", 10000),
            delay_months=delay, issued_by_id=actor.user_id)
        session.add(row)
        session.flush()
        _audit(session, actor, row, "sanction.issue")
        result = _snapshot(row)
        session.commit()
        return result
    except Exception:
        session.rollback()
        raise


def resolve_sanction(session, actor, sanction_id):
    try:
        _actor(session, actor)
        row = session.query(Sanction).filter_by(id=sanction_id, organization_id=actor.organization_id).with_for_update().first()
        if row is None:
            raise RecognitionNotFound("Sanction not found.")
        if row.is_resolved:
            raise RecognitionConflict("This sanction is already resolved.")
        before = _snapshot(row)
        row.is_resolved, row.resolved_at = True, utc_now()
        session.flush()
        _audit(session, actor, row, "sanction.resolve", before)
        result = _snapshot(row)
        session.commit()
        return result
    except Exception:
        session.rollback()
        raise
