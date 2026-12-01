"""Bounded asynchronous imports with durable, atomic per-row checkpoints.

Workers use independent sessions. Replaying a job processes only uncommitted rows.
No broker, scheduler, or production worker service is required.
"""
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import BoundedSemaphore, Lock
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func, or_
from sqlalchemy.exc import DBAPIError

from app import db
from app.config import get_settings
from app.organization_access import organization_is_active
from app.schemas.employees import EmployeeCreate
from app.import_files import parse_csv, MAX_ROWS, MAX_BYTES
from src.services.import_format import TEMPLATE_HEADERS, SANCTION_TYPES, _normalize_degree
from src.services.onboarding_service import starting_title, manager_for, onboarding_unit, import_history
from src.core.time import utc_now
from src.database.connection import log_action
from src.database.models import Employee, ImportJob, Organization, SystemUser, Title, OrgUnit
from src.services.employee_service import _validate_salary
from src.services.employee_service import EmployeeActor, EmployeeServiceError, _create_employee

executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="myhr-import")
capacity = BoundedSemaphore(8)
active = set()
active_lock = Lock()
# SQLite has no SELECT FOR UPDATE; serialize local worker transactions.
local_lock = Lock()


def validate_row(raw):
    errors = list(raw.get("_plan_errors", []))
    extras = set(TEMPLATE_HEADERS) - set(EmployeeCreate.model_fields)
    data = {key:value for key,value in raw.items() if not key.startswith("_") and key not in extras}
    degree = _normalize_degree(data.get("degree"))
    if degree: data["degree"] = degree
    if "base_salary" in data: data["base_salary"] = str(data["base_salary"]).replace(",", "")
    if "status" in data: data["status"] = str(data["status"]).lower()
    # Legacy onboarding resolves the title from the tenant after validation.
    legacy = not data.get("title_id")
    if legacy: data["title_id"] = 1
    try:
        model = EmployeeCreate.model_validate(data)
    except ValidationError as exc:
        return None, errors + [".".join(map(str, error["loc"])) + ": " + error["msg"] for error in exc.errors(include_input=False, include_url=False)]
    values = model.model_dump(mode="json")
    if legacy: values["title_id"] = None
    for name in ("first_name", "last_name", "position"):
        values[name] = values[name].strip()
        if not values[name]: errors.append(name + " is required.")
    if not 0 < values["base_salary"] < float("inf"): errors.append("Base salary must be finite and greater than zero.")
    if model.join_date > utc_now().date(): errors.append("Join date cannot be in the future.")
    if model.date_of_birth and model.date_of_birth >= model.join_date: errors.append("Date of birth must be earlier than the join date.")
    for key in ("work_email", "personal_email"):
        if values.get(key):
            values[key] = values[key].lower().strip()
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", values[key]): errors.append(key + " format is invalid.")
    if legacy and not raw.get("department"): errors.append("Department is required for onboarding rows.")
    for key in ("department", "division", "unit", "team"):
        if len(raw.get(key, "")) > 255: errors.append(key + " exceeds 255 characters.")
    code = raw.get("employee_id", "").upper()
    if len(code) > 20: errors.append("Employee ID must be 20 characters or fewer.")
    history = {}
    for key in ("commendation_months", "active_sanction_months"):
        try:
            value = float(raw.get(key) or 0)
            if not value.is_integer(): raise ValueError()
            history[key] = int(value)
            allowed = {0,1,3,6} if key == "commendation_months" else range(13)
            if history[key] not in allowed: raise ValueError()
        except (ValueError, OverflowError): errors.append(key + " is outside its allowed months.")
    for key in ("latest_performance_score", "goal_score", "competency_score", "conduct_score", "teamwork_score"):
        history[key] = None
        if raw.get(key):
            try:
                history[key] = float(raw[key])
                if not 0 <= history[key] <= 100: raise ValueError()
            except ValueError: errors.append(key + " must be a finite number between 0 and 100.")
    kind = raw.get("sanction_type", "written_warning").lower()
    if kind not in SANCTION_TYPES: errors.append("Sanction type is invalid.")
    history["sanction_type"] = SANCTION_TYPES.get(kind, "written_warning")
    for key,limit in (("performance_review_type",50),("performance_review_period",100)):
        history[key] = raw.get(key)
        if len(raw.get(key, "")) > limit: errors.append(key + " is too long.")
    values["_history"] = history
    return values, errors


def plan_rows(rows):
    """Stable dependency order with source-row diagnostics; never trust client metadata."""
    planned = [dict(raw, _source_row=i+1, _plan_errors=[]) for i,raw in enumerate(rows)]
    codes = {}; emails = {}
    for i,row in enumerate(planned):
        for key,lookup in (("employee_id",codes),("work_email",emails)):
            value = row.get(key, "").strip().lower()
            if value:
                if value in lookup: row["_plan_errors"].append(key + " is duplicated in this file.")
                else: lookup[value] = i
    dependencies = {}
    for i,row in enumerate(planned):
        refs = {lookup[row[key].strip().lower()] for key,lookup in (("manager_employee_id",codes),("manager_work_email",emails)) if row.get(key, "").strip().lower() in lookup}
        if len(refs) > 1: row["_plan_errors"].append("Manager identifiers refer to different rows.")
        if refs: dependencies[i] = min(refs)
    pending = set(range(len(planned))); ordered = []
    while pending:
        ready = sorted(i for i in pending if dependencies.get(i) not in pending)
        if not ready:
            for i in sorted(pending):
                planned[i]["_plan_errors"].append("Manager references contain or depend on a cycle.")
            ordered.extend(sorted(pending)); break
        ordered.extend(ready); pending.difference_update(ready)
    return [planned[i] for i in ordered]


def resolve_values(session, tenant, raw, values):
    values = dict(values)
    if values["title_id"] is None: values["title_id"] = starting_title(session, tenant, values["degree"]).id
    manager = manager_for(session, tenant, dict(raw, reports_to_id=values["reports_to_id"]))
    if manager: values["reports_to_id"] = manager.id
    code = raw.get("employee_id", "").upper()
    if code and session.query(Employee.id).filter(Employee.organization_id==tenant, func.upper(Employee.employee_id)==code).first():
        raise EmployeeServiceError("Employee ID already exists in this organization.")
    return values


def actor_for(session, context):
    if not organization_is_active(session, context.organization_id):
        raise HTTPException(403, "This organization is suspended.")
    query = session.query(SystemUser).filter_by(organization_id=context.organization_id, role="admin", is_active=True)
    profile = query.filter_by(id=context.user_id).first() if context.user_id else query.order_by(SystemUser.id).first()
    if profile is None:
        raise HTTPException(403, "An active administrator profile is required.")
    return profile


def preview_rows(session, tenant, rows):
    """Batch-load referenced records; preview is read-only and has no N+1 queries."""
    titles = {row.id:row for row in session.query(Title).filter_by(organization_id=tenant)}
    units = {row.id for row in session.query(OrgUnit.id).filter_by(organization_id=tenant)}
    codes = {row.get(key, "").upper() for row in rows for key in ("employee_id","manager_employee_id")} - {""}
    emails = {row.get(key, "").lower() for row in rows for key in ("work_email","manager_work_email")} - {""}
    ids = set()
    for row in rows:
        try:
            if row.get("reports_to_id"): ids.add(int(float(row["reports_to_id"])))
        except (ValueError,OverflowError): pass
    employees = session.query(Employee).filter(Employee.organization_id==tenant, or_(
        func.upper(Employee.employee_id).in_(codes), func.lower(Employee.work_email).in_(emails), Employee.id.in_(ids))).all()
    def unique_lookup(key):
        lookup = {}
        for row in employees:
            value = key(row)
            if value:
                lookup[value] = None if value in lookup else (row.id, row.status)
        return lookup
    by_code = unique_lookup(lambda row:row.employee_id.upper())
    by_email = unique_lookup(lambda row:row.work_email.lower() if row.work_email else None)
    by_id = {row.id:(row.id,row.status) for row in employees}
    results = []
    for raw in rows:
        values, errors = validate_row(raw)
        if values:
            code = raw.get("employee_id", "").upper(); email = values.get("work_email")
            if code and code in by_code: errors.append("Employee ID already exists in this organization.")
            if email and email in by_email: errors.append("Work email already exists or is duplicated in this file.")
            title = titles.get(values["title_id"])
            if values["title_id"] is None:
                choices = [t for t in titles.values() if (t.name=="Other" if values["degree"]=="Other" else t.degree_requirement==values["degree"])]
                title = max(choices,key=lambda t:t.id) if choices else next((t for t in titles.values() if t.name=={"BSc":"L7","MSc":"L6","PhD":"L5"}.get(values["degree"])),None)
            if title is None: errors.append("The selected or degree-based title is unavailable in this organization.")
            else:
                try: _validate_salary(title, values["base_salary"])
                except EmployeeServiceError as exc: errors.append(str(exc))
            if values["org_unit_id"] and values["org_unit_id"] not in units: errors.append("Organization unit is unavailable in this organization.")
            managers = []
            for lookup,key,normal in ((by_code,"manager_employee_id",str.upper),(by_email,"manager_work_email",str.lower)):
                if raw.get(key): managers.append(lookup.get(normal(raw[key])))
            if values["reports_to_id"]: managers.append(by_id.get(values["reports_to_id"]))
            if any(not manager or manager[1]!="active" for manager in managers): errors.append("Referenced manager is unavailable, inactive, or invalid in this file.")
            elif len({manager[0] for manager in managers}) > 1: errors.append("Manager identifiers refer to different employees.")
            if not errors:
                virtual = (-raw["_source_row"],values["status"])
                if code: by_code[code]=virtual
                if email: by_email[email]=virtual
        results.append(dict(row=raw["_source_row"], name=" ".join(raw.get(k,"") for k in ("first_name","last_name")),
                            status="invalid" if errors else "valid", errors=errors))
    return sorted(results,key=lambda row:row["row"])


def cancel_job(session, context, job_id, expired=False, system=False):
    session.query(Organization).filter_by(id=context.organization_id).with_for_update().one()
    actor = None if system else actor_for(session, context)
    job = get_job(session, context.organization_id, job_id)
    if expired and job.updated_at > utc_now()-timedelta(days=get_settings().import_upload_retention_days): return job
    if job.state not in ("queued","running","interrupted"):
        raise HTTPException(409, "Only an unfinished import can be cancelled.")
    job.state = "expired" if expired else "cancelled"; job.rows_json="[]"; job.updated_at=utc_now()
    job.error = "Upload expired after the configured inactivity period." if expired else None
    log_action(session, organization_id=context.organization_id, performed_by_id=actor.id if actor else None,
        action="import.expire" if expired else "import.cancel", target_table="import_job",
        description=f"Import {job.state}; {job.succeeded} previously imported employees retained",
        after_value=json.dumps({"job_id":job.id,"processed":job.processed,"total":job.total,"imported":job.succeeded}))
    session.commit(); return job


def purge_job(session, context, job_id, system=False):
    session.query(Organization).filter_by(id=context.organization_id).with_for_update().one()
    actor = None if system else actor_for(session, context)
    job = get_job(session, context.organization_id, job_id)
    if system and job.updated_at > utc_now()-timedelta(days=get_settings().import_result_retention_days): return job
    if job.state in ("queued","running","interrupted"):
        raise HTTPException(409, "Cancel or finish an import before purging its payload.")
    if job.state != "purged":
        job.state="purged"; job.rows_json="[]"; job.results_json="[]"; job.error=None; job.updated_at=utc_now()
        log_action(session, organization_id=context.organization_id, performed_by_id=actor.id if actor else None,
            action="import.purge", target_table="import_job", description="Import payload and row details purged; audit and counts retained",
            after_value=json.dumps({"job_id":job.id}))
        session.commit()
    return job


def create_job(session, context, rows, key):
    canonical = json.dumps(rows, sort_keys=True, separators=(",", ":"), allow_nan=False)
    if len(canonical.encode()) > MAX_BYTES:
        raise HTTPException(422, "Import payload must be at most 1 MB.")
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    session.query(Organization).filter_by(id=context.organization_id).with_for_update().one()
    profile = actor_for(session, context)
    existing = session.query(ImportJob).filter_by(organization_id=context.organization_id, idempotency_key=key).first()
    if existing:
        if existing.request_digest != digest:
            raise HTTPException(409, "This request key was already used for different rows.")
        return existing
    count = session.query(ImportJob).filter(ImportJob.organization_id == context.organization_id,
                                           ImportJob.state.in_(["queued", "running", "interrupted"])).count()
    if count >= 3:
        raise HTTPException(409, "Finish or resume existing imports before starting another (maximum 3 active jobs).")
    job = ImportJob(id=str(uuid4()), organization_id=context.organization_id, actor_id=profile.id,
                    idempotency_key=key, request_digest=digest, total=len(rows), rows_json=json.dumps(plan_rows(rows)),
                    state="queued", processed=0, succeeded=0, failed=0, results_json="[]")
    session.add(job); session.commit(); session.refresh(job)
    return job


def job_data(job, detail=True):
    result = dict(id=job.id, state=job.state, total=job.total, processed=job.processed,
                  succeeded=job.succeeded, failed=job.failed, error=job.error,
                  created_at=job.created_at.isoformat(), updated_at=job.updated_at.isoformat())
    if detail:
        result["results"] = sorted(json.loads(job.results_json), key=lambda row:row["row"])
    return result


def get_job(session, tenant, job_id):
    job = session.query(ImportJob).filter_by(organization_id=tenant, id=job_id).first()
    if job is None:
        raise HTTPException(404, "Import job not found.")
    return job


def session_for(context):
    session = db.SessionLocal()
    if get_settings().auth_mode == "supabase":
        session.info["rls_claims"] = {"sub": context.auth_user_id, "organization_id": context.organization_id, "app_role": context.role}
    return session


def process_one(session, context, job_id):
    """One transaction owns a row, its generated reference, audit and result."""
    if session.get_bind().dialect.name == "sqlite":
        # Python sqlite3's deferred BEGIN otherwise lets RELEASE SAVEPOINT commit
        # the employee before the job checkpoint. Start the real outer transaction.
        session.connection().exec_driver_sql("BEGIN IMMEDIATE")
    session.query(Organization).filter_by(id=context.organization_id).with_for_update().one()
    job = session.query(ImportJob).filter_by(organization_id=context.organization_id, id=job_id).with_for_update().first()
    if job is None or job.state not in ("queued", "running"):
        return False
    profile = session.query(SystemUser).filter_by(id=job.actor_id, organization_id=context.organization_id, role="admin", is_active=True).first()
    if not organization_is_active(session, context.organization_id) or profile is None or (get_settings().auth_mode == "supabase" and
                           (not context.auth_user_id or profile.auth_user_id != context.auth_user_id)):
        job.state = "interrupted"; job.error = "The organization or submitting administrator is no longer active. Restore access before resuming."
        session.commit(); return False
    rows = json.loads(job.rows_json)
    if job.processed < job.total:
        index = job.processed
        values, errors = validate_row(rows[index])
        source_row = rows[index].get("_source_row", index + 1)
        result = dict(row=source_row, status="invalid", errors=errors)
        if not errors:
            try:
                with session.begin_nested():
                    email = values.get("work_email")
                    if email and session.query(Employee.id).filter(Employee.organization_id == context.organization_id,
                            func.lower(Employee.work_email) == email).first():
                        raise EmployeeServiceError("Work email already exists in this organization or an earlier imported row.")
                    actor = EmployeeActor(context.organization_id, profile.id, "admin")
                    values = resolve_values(session, context.organization_id, rows[index], values)
                    history = values.pop("_history")
                    if not rows[index].get("title_id") and not values.get("org_unit_id"):
                        values["org_unit_id"] = onboarding_unit(session, actor, rows[index], values["degree"]).id
                    employee = _create_employee(session, EmployeeActor(context.organization_id, profile.id, "admin"),
                                                EmployeeCreate.model_validate(values).model_dump(), commit=False, employee_reference=rows[index].get("employee_id"))
                    import_history(session, actor, employee, history)
                    session.flush()
                    result = dict(row=source_row, status="imported", employee_id=employee.id,
                                  employee_reference=employee.employee_id, errors=[])
            except EmployeeServiceError as exc:
                result = dict(row=source_row, status="invalid", errors=[str(exc)])
        job.results_json = json.dumps(json.loads(job.results_json) + [result])
        job.processed += 1
        if result["status"] == "imported": job.succeeded += 1
        else: job.failed += 1
        job.state = "running"; job.error = None; job.updated_at = utc_now()
    if job.processed == job.total:
        job.state = "completed" if job.failed == 0 else "completed_with_errors"
        # Raw upload is no longer required; results retain safe row diagnostics.
        job.rows_json = "[]"
        log_action(session, action="import.bulk_employees", organization_id=context.organization_id,
                   performed_by_id=profile.id, target_table="import_job", target_id=None,
                   description=f"Bulk employee import completed: {job.succeeded} employees imported",
                   after_value=json.dumps({"job_id": job.id, "total": job.total, "imported": job.succeeded, "failed": job.failed}))
    session.commit()
    return job.state == "running"


def run_job(context, job_id, factory=None):
    make_session = factory or (lambda: session_for(context))
    try:
        while True:
            with local_lock:
                with make_session() as session:
                    if not process_one(session, context, job_id):
                        break
    except Exception:
        # Never publish raw database errors, uploaded cells, or credentials.
        try:
            with make_session() as session:
                session.query(Organization).filter_by(id=context.organization_id).with_for_update().one()
                job = session.query(ImportJob).filter_by(organization_id=context.organization_id, id=job_id).with_for_update().first()
                if job and job.state in ("queued", "running"):
                    job.state = "interrupted"; job.error = "Processing was interrupted. Resume to continue from the last committed row."
                    job.updated_at = utc_now(); session.commit()
        except DBAPIError:
            pass  # A database outage leaves the durable checkpoint available for retry.


def schedule(context, job_id):
    with active_lock:
        if job_id in active or not capacity.acquire(blocking=False):
            return False
        active.add(job_id)
    def work():
        try: run_job(context, job_id)
        finally:
            with active_lock: active.discard(job_id)
            capacity.release()
    try:
        executor.submit(work)
    except RuntimeError:
        with active_lock: active.discard(job_id)
        capacity.release(); return False
    return True


def resume_job(session, context, job_id):
    session.query(Organization).filter_by(id=context.organization_id).with_for_update().one()
    job = get_job(session, context.organization_id, job_id)
    if job.state not in ("interrupted", "queued", "running"):
        raise HTTPException(409, "This import is complete. Correct invalid rows and submit a new job.")
    if job.state == "running" and job.updated_at > utc_now() - timedelta(seconds=60):
        raise HTTPException(409, "This import is still processing. Wait for progress before resuming.")
    profile = actor_for(session, context)
    if profile.id != job.actor_id:
        raise HTTPException(403, "Only the submitting administrator can resume this import.")
    job.state = "queued"; job.error = None; job.updated_at = utc_now(); session.commit()
    return job
