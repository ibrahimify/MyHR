"""Bounded, durable synthetic-only demonstration jobs.

A claimed job has a lease token; stale work can be retried, and an older worker
cannot publish after a retry. Model work never receives a database session.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from dataclasses import asdict
import json
from threading import BoundedSemaphore, Lock
from uuid import uuid4

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy import exists, select

from app import db
from app.config import get_settings
from app.organization_access import organization_is_active
from app.context import OrganizationContext
from app.imports import actor_for, session_for
from src.core.time import utc_now
from src.database.models import Organization, SyntheticReviewJob, SystemUser, PlatformOrganizationStatus

executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="synthetic-review")
capacity = BoundedSemaphore(1)
local_lock = Lock()
LEASE_TIMEOUT = timedelta(minutes=10)


def get_job(session, tenant_id, job_id, lock=False):
    query = session.query(SyntheticReviewJob).filter_by(organization_id=tenant_id, id=job_id)
    job = (query.with_for_update() if lock else query).first()
    if not job:
        raise HTTPException(404, "Synthetic review job not found.")
    return job


def job_data(job, include_result=False):
    result = dict(id=job.id, scenario_index=job.scenario_index, state=job.state,
                  progress=job.progress, stage=job.stage, error=job.error,
                  created_at=job.created_at, updated_at=job.updated_at)
    if include_result:
        result["result"] = json.loads(job.result_json) if job.result_json else None
    return result


def create_job(session, context, scenario_index):
    session.query(Organization).filter_by(id=context.organization_id).with_for_update().one()
    actor = actor_for(session, context)
    # Bound both concurrent work and retained results per tenant.
    count = session.query(SyntheticReviewJob).filter_by(organization_id=context.organization_id).filter(SyntheticReviewJob.state != "purged").count()
    if count >= 20:
        raise HTTPException(409, "Remove an older synthetic review before starting another.")
    job = SyntheticReviewJob(id=str(uuid4()), organization_id=context.organization_id,
        actor_id=actor.id, scenario_index=scenario_index, state="queued", progress=0,
        stage="queued", created_at=utc_now(), updated_at=utc_now())
    session.add(job); session.commit(); return job


def _actor_valid(session, context, job):
    actor = session.query(SystemUser).filter_by(id=job.actor_id, organization_id=context.organization_id,
                                               role="admin", is_active=True).first()
    return bool(organization_is_active(session, context.organization_id) and actor and (get_settings().auth_mode != "supabase" or (context.auth_user_id is not None and actor.auth_user_id == context.auth_user_id)))


def claim(session, context, job_id):
    session.query(Organization).filter_by(id=context.organization_id).with_for_update().one()
    job = get_job(session, context.organization_id, job_id, lock=True)
    actor = actor_for(session, context)
    if actor.id != job.actor_id:
        raise HTTPException(403, "Only the submitting administrator can run this review.")
    if job.state == "running" and job.updated_at > utc_now() - LEASE_TIMEOUT:
        raise HTTPException(409, "This review is still running.")
    if job.state not in ("queued", "running", "failed"):
        raise HTTPException(409, "This review cannot be restarted.")
    job.lease_token = str(uuid4()); job.state = "running"; job.progress = 0
    job.stage = "starting"; job.error = None; job.updated_at = utc_now()
    token = job.lease_token; scenario = job.scenario_index
    session.commit(); return token, scenario


def update_worker(context, job_id, token, *, progress=None, stage=None, result=None, failure=False):
    with local_lock, session_for(context) as session:
        organization = session.query(Organization).filter_by(id=context.organization_id).with_for_update().first()
        if organization is None:
            return False
        job = get_job(session, context.organization_id, job_id, lock=True)
        if job.state != "running" or job.lease_token != token:
            return False
        if not _actor_valid(session, context, job):
            job.state = "failed"; job.error = "The organization or submitting administrator is no longer active."
            job.lease_token = None; job.updated_at = utc_now(); session.commit(); return False
        if failure:
            job.state = "failed"; job.error = "The synthetic analysis failed. You can retry it."
            job.lease_token = None
        elif result is not None:
            job.result_json = json.dumps(jsonable_encoder(asdict(result)), separators=(",", ":"), allow_nan=False)
            job.state = "completed"; job.progress = 100; job.stage = "complete"; job.lease_token = None
        else:
            job.progress = min(99, max(0, int(progress))); job.stage = stage
        job.updated_at = utc_now(); session.commit(); return not failure


def start(context, job_id):
    if not capacity.acquire(blocking=False):
        raise HTTPException(503, "A synthetic analysis is already running on this server. Try again shortly.")
    try:
        with local_lock, session_for(context) as session:
            token, scenario = claim(session, context, job_id)
    except BaseException:
        capacity.release(); raise
    def work():
        try:
            from src.services.anomaly_detection.demo_pipeline import run_demo_scenario
            class Cancelled(Exception): pass
            def progress(value, stage):
                if not update_worker(context, job_id, token, progress=value, stage=stage):
                    raise Cancelled()
            result = run_demo_scenario(scenario, n_jobs=1, progress=progress)
            update_worker(context, job_id, token, result=result)
        except Exception:
            try: update_worker(context, job_id, token, failure=True)
            except Exception: pass  # Lease expiry enables an explicit retry after an outage.
        finally:
            capacity.release()
    try: executor.submit(work)
    except RuntimeError:
        capacity.release()
        update_worker(context, job_id, token, failure=True)
        raise HTTPException(503, "Synthetic analysis is unavailable. Try again.")


def purge(session, context, job_id):
    session.query(Organization).filter_by(id=context.organization_id).with_for_update().one()
    actor_for(session, context)
    job = get_job(session, context.organization_id, job_id, lock=True)
    job.state = "purged"; job.result_json = None; job.lease_token = None
    job.error = None; job.updated_at = utc_now(); session.commit(); return job


def dispatch_once(factory=None, schedule_fn=None):
    """Discover eligible metadata only; model work uses tenant-scoped sessions."""
    settings = get_settings()
    with (factory or db.SessionLocal)() as session:
        query = (session.query(SyntheticReviewJob.id, SyntheticReviewJob.organization_id,
                               SyntheticReviewJob.actor_id, SystemUser.auth_user_id)
                 .join(SystemUser, (SystemUser.id == SyntheticReviewJob.actor_id) &
                       (SystemUser.organization_id == SyntheticReviewJob.organization_id))
                 .filter(SystemUser.role == "admin", SystemUser.is_active.is_(True))
                 .filter(~exists(select(PlatformOrganizationStatus.organization_id).where(
                     PlatformOrganizationStatus.organization_id == SyntheticReviewJob.organization_id,
                     PlatformOrganizationStatus.is_active.is_(False))))
                 .filter((SyntheticReviewJob.state == "queued") |
                         ((SyntheticReviewJob.state == "running") &
                          (SyntheticReviewJob.updated_at <= utc_now() - LEASE_TIMEOUT))))
        if settings.auth_mode == "supabase":
            query = query.filter(SystemUser.auth_user_id.is_not(None))
        candidates = query.order_by(SyntheticReviewJob.updated_at, SyntheticReviewJob.id).limit(20).all()
    scheduled = 0
    for identifier, tenant_id, actor_id, auth_id in candidates:
        context = OrganizationContext(tenant_id, actor_id, "admin", auth_id)
        try:
            (schedule_fn or start)(context, identifier)
            scheduled += 1
        except HTTPException as exc:
            if exc.status_code == 503: break
            if exc.status_code not in (403, 404, 409): raise
    return scheduled
