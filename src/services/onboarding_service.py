"""Tenant-scoped desktop onboarding behavior; caller owns the row transaction."""
import json
from sqlalchemy import func
from src.core.time import utc_now
from src.database.connection import (generate_commendation_ref, generate_sanction_ref,
    calculate_performance_rubric_score, log_action)
from src.database.models import (Employee, Title, OrgUnit, Commendation, CommendationEmployee,
                                 Sanction, PerformanceScore)
from src.services.employee_service import EmployeeServiceError
from src.services.import_format import _event_date_for


def starting_title(session, tenant, degree):
    query = session.query(Title).filter_by(organization_id=tenant)
    if degree == "Other":
        title = query.filter_by(name="Other").first()
    else:
        title = query.filter_by(degree_requirement=degree).order_by(Title.id.desc()).first()
        if title is None:
            title = query.filter_by(name={"BSc":"L7", "MSc":"L6", "PhD":"L5"}[degree]).first()
    if title is None:
        raise EmployeeServiceError("The degree's starting title is not configured in this organization.")
    return title


def manager_for(session, tenant, raw):
    matches = []
    for column, value in ((Employee.employee_id, raw.get("manager_employee_id")), (Employee.work_email, raw.get("manager_work_email"))):
        if value:
            rows = session.query(Employee).filter(Employee.organization_id==tenant, func.lower(column)==value.strip().lower()).limit(2).all()
            if len(rows) > 1:
                raise EmployeeServiceError("The manager identifier is ambiguous in this organization.")
            row = rows[0] if rows else None
            if row is None or row.status != "active":
                raise EmployeeServiceError("The referenced manager is unavailable, inactive, or failed to import.")
            matches.append(row)
    if raw.get("reports_to_id"):
        row = session.query(Employee).filter_by(organization_id=tenant, id=int(raw["reports_to_id"]), status="active").first()
        if row is None: raise EmployeeServiceError("The referenced manager is unavailable or inactive.")
        matches.append(row)
    if matches and len({row.id for row in matches}) != 1:
        raise EmployeeServiceError("Manager identifiers refer to different employees.")
    return matches[0] if matches else None


def named_unit(session, actor, name, kind, parent=None):
    query = session.query(OrgUnit).filter_by(organization_id=actor.organization_id, unit_type=kind)
    if kind == "organization":
        existing = query.order_by(OrgUnit.id).first()
    else:
        existing = query.filter_by(parent_id=parent.id if parent else None).filter(func.lower(OrgUnit.name)==name.lower()).first()
    if existing: return existing
    unit = OrgUnit(organization_id=actor.organization_id, name=name, unit_type=kind, parent_id=parent.id if parent else None)
    session.add(unit); session.flush()
    log_action(session, organization_id=actor.organization_id, performed_by_id=actor.user_id,
               action="org_unit.create", target_table="org_unit", target_id=unit.id,
               description=f"Organization unit created: {name} ({kind})",
               after_value=json.dumps({"name":name,"unit_type":kind,"parent_id":unit.parent_id}))
    return unit


def onboarding_unit(session, actor, raw, degree):
    root = named_unit(session, actor, "Imported Company", "organization")
    if degree == "Other":
        return named_unit(session, actor, "OTHERS", "division", root)
    division = named_unit(session, actor, raw.get("division") or "General Division", "division", root)
    unit = named_unit(session, actor, raw.get("department") or "Unassigned", "department", division)
    if raw.get("unit") or raw.get("team"): unit = named_unit(session, actor, raw.get("unit") or "General Unit", "unit", unit)
    if raw.get("team"): unit = named_unit(session, actor, raw["team"], "team", unit)
    return unit


def import_history(session, actor, employee, values):
    when = _event_date_for(employee.join_date)
    audit = dict(organization_id=actor.organization_id, performed_by_id=actor.user_id)
    months = values.get("commendation_months", 0)
    if months:
        record = Commendation(organization_id=actor.organization_id,
            commendation_ref=generate_commendation_ref(session, actor.organization_id),
            title="Imported Prior Commendation", description="Imported from employee onboarding file.",
            category={1:1,3:2,6:3}[months], months_impact=-months, is_team_award=False,
            issued_by_id=actor.user_id, issued_at=when)
        session.add(record); session.flush()
        session.add(CommendationEmployee(commendation_id=record.id, employee_id=employee.id))
        log_action(session, **audit, action="commendation.issue", target_table="commendation", target_id=record.id,
            description="Imported prior commendation", after_value=json.dumps({"employee_id":employee.id,"months_impact":-months,"issued_at":when.isoformat()}))
    months = values.get("active_sanction_months", 0)
    if months:
        record = Sanction(organization_id=actor.organization_id,
            sanction_ref=generate_sanction_ref(session, actor.organization_id), employee_id=employee.id,
            sanction_type=values["sanction_type"], reason="Imported active disciplinary record.", delay_months=months,
            issued_by_id=actor.user_id, issued_at=when, is_resolved=False)
        session.add(record); session.flush()
        log_action(session, **audit, action="sanction.issue", target_table="sanction", target_id=record.id,
            description="Imported active disciplinary record", after_value=json.dumps({"employee_id":employee.id,"delay_months":months,"issued_at":when.isoformat()}))
    if values.get("latest_performance_score") is not None:
        rubric = {key:values.get(key) for key in ("goal_score","competency_score","conduct_score","teamwork_score")}
        score = calculate_performance_rubric_score(**rubric)
        record = PerformanceScore(organization_id=actor.organization_id, employee_id=employee.id, evaluator_id=actor.user_id,
            score=score if score is not None else values["latest_performance_score"], max_score=100,
            review_type=values.get("performance_review_type") or "imported",
            review_period=values.get("performance_review_period") or str(utc_now().year), **rubric,
            evaluation_date=when, notes="Imported latest performance review.")
        session.add(record); session.flush()
        log_action(session, **audit, action="import.performance", target_table="performance_score", target_id=record.id,
            description="Imported latest performance review", after_value=json.dumps({"employee_id":employee.id,"score":record.score,"review_period":record.review_period}))
