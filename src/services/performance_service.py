"""Tenant-scoped performance history; scores never enact personnel decisions."""
import json
from datetime import datetime, time

from sqlalchemy.orm import Session

from src.database.connection import calculate_performance_rubric_score, PERFORMANCE_RUBRIC_WEIGHTS
from src.database.models import AuditLog, Employee, PerformanceScore, SystemUser
from src.services.employee_service import (
    EmployeeActor, EmployeeConflictError, EmployeeNotFoundError, EmployeePermissionError,
)


def _employee(session, actor, employee_id, *, lock=False):
    query = session.query(Employee).filter_by(id=employee_id, organization_id=actor.organization_id)
    if lock:
        query = query.with_for_update()
    employee = query.first()
    if employee is None:
        raise EmployeeNotFoundError("Employee not found.")
    return employee


def list_performance(session: Session, actor: EmployeeActor, employee_id: int, page=1, page_size=25):
    _employee(session, actor, employee_id)
    query = session.query(PerformanceScore).filter_by(
        organization_id=actor.organization_id, employee_id=employee_id,
    )
    return {"total": query.count(), "items": query.order_by(
        PerformanceScore.evaluation_date.desc(), PerformanceScore.id.desc(),
    ).offset((page - 1) * page_size).limit(page_size).all()}


def performance_trend(session: Session, actor: EmployeeActor, employee_id: int):
    """All dated review periods, independently of editable history pagination.

    Match the desktop trend's nonempty-period selection and chronological order.
    The API output model deliberately omits notes, evaluator and rubric fields.
    """
    _employee(session, actor, employee_id)
    return session.query(PerformanceScore).filter(
        PerformanceScore.organization_id == actor.organization_id,
        PerformanceScore.employee_id == employee_id,
        PerformanceScore.review_period.isnot(None),
        PerformanceScore.review_period != "",
    ).order_by(PerformanceScore.evaluation_date, PerformanceScore.id).all()


def save_performance(session: Session, actor: EmployeeActor, employee_id: int, values: dict, record_id=None):
    """Lock the employee so API writes cannot race the review-period check."""
    try:
        _employee(session, actor, employee_id, lock=True)
        evaluator = session.query(SystemUser).filter_by(
            id=actor.user_id, organization_id=actor.organization_id,
            role=actor.role, is_active=True,
        ).first()
        if evaluator is None or actor.role not in ("admin", "hr_officer"):
            raise EmployeePermissionError("An active organization evaluator is required.")
        record = None
        if record_id is not None:
            record = session.query(PerformanceScore).filter_by(
                id=record_id, employee_id=employee_id, organization_id=actor.organization_id,
            ).first()
            if record is None:
                raise EmployeeNotFoundError("Performance review not found.")
        duplicate = session.query(PerformanceScore).filter_by(
            employee_id=employee_id, organization_id=actor.organization_id,
            review_type=values["review_type"], review_period=values["review_period"],
        )
        if record is not None:
            duplicate = duplicate.filter(PerformanceScore.id != record.id)
        if duplicate.first() is not None:
            raise EmployeeConflictError("A review of this type already exists for this period.")
        before = _snapshot(record) if record is not None else None
        rubric = {key: values[key] for key in PERFORMANCE_RUBRIC_WEIGHTS}
        weighted = calculate_performance_rubric_score(max_score=values["max_score"], **rubric)
        data = dict(values, score=weighted if weighted is not None else values["score"])
        data["evaluation_date"] = datetime.combine(values["evaluation_date"], time.min)
        data["notes"] = data["notes"] or None
        if record is None:
            record = PerformanceScore(organization_id=actor.organization_id, employee_id=employee_id,
                                      evaluator_id=evaluator.id)
            session.add(record)
        for key, value in data.items():
            setattr(record, key, value)
        session.flush()
        session.add(AuditLog(
            organization_id=actor.organization_id, performed_by_id=evaluator.id,
            performed_by_username=evaluator.username, performed_by_name=evaluator.full_name,
            action="performance_review.update" if before else "performance_review.record",
            target_table="performance_score", target_id=record.id,
            description=f"Performance review {'updated' if before else 'recorded'} for employee #{employee_id}",
            before_value=json.dumps(before) if before else None,
            after_value=json.dumps(_snapshot(record)),
        ))
        session.commit()
        return record
    except Exception:
        session.rollback()
        raise


def _snapshot(record):
    return {key: getattr(record, key) for key in (
        "employee_id", "evaluator_id", "score", "max_score", "review_type", "review_period",
        *PERFORMANCE_RUBRIC_WEIGHTS, "notes",
    )} | {"evaluation_date": record.evaluation_date.isoformat()}
