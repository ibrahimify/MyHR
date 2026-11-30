"""Manual promotion and annual increment workflows shared by desktop and web."""
from dataclasses import dataclass
import hashlib
import json
import math

from src.core.time import utc_now
from src.database.connection import (
    calculate_months_remaining, calculate_sub_race, get_promotion_decision_evidence,
    get_increment_due_employees, log_action,
)
from src.database.models import Employee, Title, PromotionRule, PromotionHistory, SalaryIncrementHistory, Organization, Sanction
from src.services.recognition_service import RecognitionActor, _actor
from src.services.tenant_scope import tenant_scope


class ProgressionError(Exception):
    status = 422


class ProgressionNotFound(ProgressionError):
    status = 404


class ProgressionConflict(ProgressionError):
    status = 409


@dataclass(frozen=True)
class ProgressionActor(RecognitionActor):
    pass


def _employee(session, organization_id, employee_id, lock=False):
    query = session.query(Employee).filter_by(id=employee_id, organization_id=organization_id)
    if lock:
        query = query.with_for_update().populate_existing()
    employee = query.first()
    if employee is None:
        raise ProgressionNotFound("Employee not found.")
    if employee.status != "active":
        raise ProgressionConflict("Only active employees can progress.")
    return employee


def _title(session, organization_id, title_id, lock=False):
    query = session.query(Title).filter_by(id=title_id, organization_id=organization_id)
    title = (query.with_for_update().populate_existing() if lock else query).first()
    if title is None:
        raise ProgressionConflict("The employee's title relationship is invalid.")
    return title


def _salary(value):
    if not math.isfinite(value) or value < 0:
        raise ProgressionError("Salary configuration must be finite and non-negative.")
    return value


def _revision(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()


def _preview(session, organization_id, employee, kind, lock=False, due_ids=None):
    title = _title(session, organization_id, employee.title_id, lock)
    before = _salary(employee.base_salary)
    result = dict(employee_id=employee.id, employee_ref=employee.employee_id, name=employee.full_name,
                  current_title=title.name, current_title_id=title.id, salary_before=before,
                  currency=title.currency, kind=kind)
    if kind == "promotion":
        query = session.query(PromotionRule).filter_by(organization_id=organization_id,
            from_title_id=title.id, is_active=True).order_by(PromotionRule.id)
        rules = (query.with_for_update().populate_existing() if lock else query).all()
        if not rules or title.name == "Other":
            raise ProgressionConflict("No next promotion level is configured.")
        if len(rules) != 1:
            raise ProgressionConflict("Resolve the ambiguous promotion rules before approval.")
        rule = rules[0]
        target = _title(session, organization_id, rule.to_title_id, lock)
        if target.id == title.id or target.name == "Other":
            raise ProgressionConflict("The promotion target is invalid.")
        race = calculate_months_remaining(employee, session)
        evidence = get_promotion_decision_evidence(employee.id, session)
        result.update(next_title=target.name, next_title_id=target.id, rule_id=rule.id,
            base_months=rule.base_months, salary_increase_pct=target.promotion_salary_increase_pct,
            salary_after=_salary(round(before * (1 + target.promotion_salary_increase_pct / 100), 2)),
            eligible=race["eligible"], race=race, evidence=evidence)
    else:
        due = employee.id in (due_ids if due_ids is not None else {e.id for e in get_increment_due_employees(session)})
        after = before * (1 + title.annual_increment_value / 100) if title.annual_increment_type == "percentage" else before + title.annual_increment_value
        result.update(eligible=due, salary_after=_salary(round(after, 2)), increment_type=title.annual_increment_type,
            increment_value=title.annual_increment_value,
            last_applied=employee.annual_increment_last_applied.isoformat() if employee.annual_increment_last_applied else None)
    result["revision"] = _revision(result)
    return result


def preview(session, organization_id, employee_id, kind):
    with tenant_scope(session, organization_id):
        return _preview(session, organization_id, _employee(session, organization_id, employee_id), kind)


def workspace(session, organization_id):
    with tenant_scope(session, organization_id):
        employees = session.query(Employee).filter_by(organization_id=organization_id, status="active").order_by(Employee.id).all()
        promotions, increments = [], []
        due_ids = {e.id for e in get_increment_due_employees(session)}
        for employee in employees:
            try:
                row = _preview(session, organization_id, employee, "promotion")
                promotions.append(row)
            except ProgressionConflict:
                pass
            row = _preview(session, organization_id, employee, "increment", due_ids=due_ids)
            if row["eligible"]:
                increments.append(row)
        return dict(promotions=promotions, increments=increments, rules=_rules(session, organization_id),
                    history=_history(session, organization_id))


def approve(session, actor, employee_id, kind, revision, notes=""):
    try:
        with tenant_scope(session, actor.organization_id):
            _actor(session, actor)
            session.query(Organization.id).filter_by(id=actor.organization_id).with_for_update().one()
            employee = _employee(session, actor.organization_id, employee_id, True)
            # Issuance already locks the employee. Lock existing sanctions too
            # so a simultaneous resolution cannot change evidence mid-approval.
            session.query(Sanction).filter_by(organization_id=actor.organization_id,
                employee_id=employee.id).order_by(Sanction.id).with_for_update().all()
            data = _preview(session, actor.organization_id, employee, kind, True)
            if not data["eligible"]:
                raise ProgressionConflict("The employee is no longer eligible. Refresh before approving.")
            if data["revision"] != revision:
                raise ProgressionConflict("The reviewed information changed. Refresh and review it again.")
            before = {"title": data["current_title"], "base_salary": data["salary_before"]}
            employee.base_salary = data["salary_after"]
            if kind == "promotion":
                sub_race = calculate_sub_race(employee, session)
                employee.title_id = data["next_title_id"]
                session.add(PromotionHistory(organization_id=actor.organization_id, employee_id=employee.id,
                    from_title_id=data["current_title_id"], to_title_id=data["next_title_id"],
                    approved_by_id=actor.user_id, basis="accelerated" if data["race"]["commendation_reduction"] > 0 else "time_based",
                    months_taken=data["race"]["months_elapsed"], notes=(
                        f"Sub-race completed from {sub_race['current_step_label']} to {data['next_title']}. "
                        f"Commendation: -{data['race']['commendation_reduction']}mo, Sanction: +{data['race']['sanction_addition']}mo. {notes}")))
                action = "promotion.approve"
                after = {"title": data["next_title"], "base_salary": data["salary_after"]}
                description = f"Promoted {employee.full_name}: {data['current_title']} to {data['next_title']}; salary +{data['salary_increase_pct']:.1f}%"
            else:
                employee.annual_increment_last_applied = utc_now()
                sub_race = calculate_sub_race(employee, session)
                session.add(SalaryIncrementHistory(organization_id=actor.organization_id, employee_id=employee.id,
                    approved_by_id=actor.user_id, salary_before=data["salary_before"], salary_after=data["salary_after"],
                    increment_type=data["increment_type"], increment_value=data["increment_value"],
                    notes=f"Sub-race milestone {sub_race['current_step_label']}. {notes}".strip()))
                action = "salary_increment.apply"
                before = {"base_salary": data["salary_before"]}
                after = {"base_salary": data["salary_after"]}
                description = f"Annual salary increment applied: {data['salary_before']} to {data['salary_after']}"
            log_action(session, action=action, performed_by_id=actor.user_id, organization_id=actor.organization_id,
                target_table="employee", target_id=employee.id, description=description,
                before_value=json.dumps(before), after_value=json.dumps(after))
            session.flush()
            session.commit()
            return data | {"success": True}
    except Exception:
        session.rollback()
        raise


def _rules(session, organization_id):
    return [dict(id=r.id, from_title=r.from_title.name, to_title=r.to_title.name,
        base_months=r.base_months, salary_increase_pct=r.to_title.promotion_salary_increase_pct,
        is_active=r.is_active) for r in session.query(PromotionRule).filter_by(organization_id=organization_id).order_by(PromotionRule.id)
        if r.from_title is not None and r.to_title is not None]


def update_rule(session, actor, rule_id, base_months, salary_increase_pct):
    try:
        with tenant_scope(session, actor.organization_id):
            _actor(session, actor)
            session.query(Organization.id).filter_by(id=actor.organization_id).with_for_update().one()
            rule = session.query(PromotionRule).filter_by(id=rule_id, organization_id=actor.organization_id).with_for_update().first()
            if rule is None:
                raise ProgressionNotFound("Promotion rule not found.")
            _title(session, actor.organization_id, rule.from_title_id)
            target = _title(session, actor.organization_id, rule.to_title_id, True)
            if type(base_months) is not int or not 1 <= base_months <= 120 or not math.isfinite(salary_increase_pct) or not 0 <= salary_increase_pct <= 100:
                raise ProgressionError("Duration must be 1-120 months and salary increase 0-100%.")
            before = dict(base_months=rule.base_months, salary_increase_pct=target.promotion_salary_increase_pct)
            rule.base_months, target.promotion_salary_increase_pct = base_months, salary_increase_pct
            after = dict(base_months=base_months, salary_increase_pct=salary_increase_pct)
            log_action(session, action="promotion_rule.update", performed_by_id=actor.user_id,
                organization_id=actor.organization_id, target_table="promotion_rule", target_id=rule.id,
                description=f"Rule updated: {before['base_months']} to {base_months} months; salary {before['salary_increase_pct']:.1f}% to {salary_increase_pct:.1f}%",
                before_value=json.dumps(before), after_value=json.dumps(after))
            session.commit()
            return after | {"id": rule_id}
    except Exception:
        session.rollback()
        raise


def _history(session, organization_id):
    rows = []
    for model, date in ((PromotionHistory, PromotionHistory.promoted_at), (SalaryIncrementHistory, SalaryIncrementHistory.applied_at)):
        for record in session.query(model).filter(model.organization_id == organization_id).order_by(date.desc()).limit(100):
            if record.employee is None:
                continue
            is_promotion = model is PromotionHistory
            rows.append(dict(id=record.id, kind="promotion" if is_promotion else "increment", name=record.employee.full_name,
                occurred_at=(record.promoted_at if is_promotion else record.applied_at).isoformat(),
                detail=f"{record.from_title.name} to {record.to_title.name}" if is_promotion and record.from_title and record.to_title else
                    f"{record.salary_before} to {record.salary_after}" if not is_promotion else "Unavailable title",
                notes=record.notes))
    return sorted(rows, key=lambda row: row["occurred_at"], reverse=True)[:100]
