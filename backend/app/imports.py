"""Bounded asynchronous imports with durable, atomic per-row checkpoints.

Workers use independent sessions. Replaying a job processes only uncommitted rows.
No broker, scheduler, or production worker service is required.
"""
import csv
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import StringIO
from threading import BoundedSemaphore, Lock
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func
from sqlalchemy.exc import DBAPIError

from app import db
from app.config import get_settings
from app.schemas.employees import EmployeeCreate
from src.core.time import utc_now
from src.database.connection import log_action
from src.database.models import Employee, ImportJob, Organization, SystemUser
from src.services.employee_service import EmployeeActor, EmployeeServiceError, _create_employee

MAX_ROWS = 500
MAX_BYTES = 1_000_000
executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="myhr-import")
capacity = BoundedSemaphore(8)
active = set()
active_lock = Lock()
# SQLite has no SELECT FOR UPDATE; serialize local worker transactions.
local_lock = Lock()


def parse_csv(content):
    if len(content.encode("utf-8")) > MAX_BYTES:
        raise HTTPException(422, "CSV must be at most 1 MB.")
    try:
        reader = csv.DictReader(StringIO(content.lstrip("\ufeff")), strict=True)
        headers = reader.fieldnames
        allowed = set(EmployeeCreate.model_fields)
        if not headers or len(headers) != len(set(headers)) or set(headers) - allowed:
            raise HTTPException(422, "CSV headers must be unique employee field names from the template.")
        required = {name for name, field in EmployeeCreate.model_fields.items() if field.is_required()}
        if required - set(headers):
            raise HTTPException(422, "Missing required columns: " + ", ".join(sorted(required - set(headers))))
        rows = []
        for raw in reader:
            if None in raw:
                raise HTTPException(422, "A CSV row has more cells than headers.")
            if not any((value or "").strip() for value in raw.values()):
                continue
            rows.append({key: value.strip() for key, value in raw.items() if value is not None and value.strip()})
            if len(rows) > MAX_ROWS:
                raise HTTPException(422, "Imports are limited to 500 rows.")
        if not rows:
            raise HTTPException(422, "CSV contains no employee rows.")
        return rows
    except csv.Error as exc:
        raise HTTPException(422, "CSV could not be parsed.") from exc


def validate_row(raw):
    try:
        model = EmployeeCreate.model_validate(raw)
    except ValidationError as exc:
        # Do not persist arbitrary input or raw database/exception messages.
        return None, [".".join(map(str, error["loc"])) + ": " + error["msg"] for error in exc.errors(include_input=False, include_url=False)]
    values = model.model_dump(mode="json")
    for name in ("first_name", "last_name", "position"):
        values[name] = values[name].strip()
        if not values[name]:
            return None, [name + " is required."]
    if not 0 < values["base_salary"] < float("inf"):
        return None, ["Base salary must be a finite number greater than zero."]
    if model.join_date > utc_now().date():
        return None, ["Join date cannot be in the future."]
    if values.get("work_email"):
        values["work_email"] = values["work_email"].lower().strip()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", values["work_email"]):
            return None, ["Work email format is invalid."]
    return values, []


def actor_for(session, context):
    query = session.query(SystemUser).filter_by(organization_id=context.organization_id, role="admin", is_active=True)
    profile = query.filter_by(id=context.user_id).first() if context.user_id else query.order_by(SystemUser.id).first()
    if profile is None:
        raise HTTPException(403, "An active administrator profile is required.")
    return profile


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
                    idempotency_key=key, request_digest=digest, total=len(rows), rows_json=canonical,
                    state="queued", processed=0, succeeded=0, failed=0, results_json="[]")
    session.add(job); session.commit(); session.refresh(job)
    return job


def job_data(job, detail=True):
    result = dict(id=job.id, state=job.state, total=job.total, processed=job.processed,
                  succeeded=job.succeeded, failed=job.failed, error=job.error,
                  created_at=job.created_at.isoformat(), updated_at=job.updated_at.isoformat())
    if detail:
        result["results"] = json.loads(job.results_json)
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
    if profile is None:
        job.state = "interrupted"; job.error = "The submitting administrator is no longer active. Restore access before resuming."
        session.commit(); return False
    rows = json.loads(job.rows_json)
    if job.processed < job.total:
        index = job.processed
        values, errors = validate_row(rows[index])
        result = dict(row=index + 1, status="invalid", errors=errors)
        if not errors:
            try:
                with session.begin_nested():
                    email = values.get("work_email")
                    if email and session.query(Employee.id).filter(Employee.organization_id == context.organization_id,
                            func.lower(Employee.work_email) == email).first():
                        raise EmployeeServiceError("Work email already exists in this organization or an earlier imported row.")
                    # The shared service validates all referenced titles, units and active managers.
                    employee = _create_employee(session, EmployeeActor(context.organization_id, profile.id, "admin"),
                                                EmployeeCreate.model_validate(values).model_dump(), commit=False)
                    session.flush()
                    result = dict(row=index + 1, status="imported", employee_id=employee.id,
                                  employee_reference=employee.employee_id, errors=[])
            except EmployeeServiceError as exc:
                result = dict(row=index + 1, status="invalid", errors=[str(exc)])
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
