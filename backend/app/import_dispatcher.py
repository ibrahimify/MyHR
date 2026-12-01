"""Built-in restart recovery and retention; no external background service."""
from contextlib import asynccontextmanager
from datetime import timedelta
from threading import Event, Thread
from sqlalchemy import or_, and_, exists, select
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException

from app import db
from app.config import get_settings
from app.context import OrganizationContext
from app.imports import (session_for, schedule, local_lock, cancel_job, purge_job)
from app.synthetic_reviews import dispatch_once as dispatch_synthetic_reviews
from src.core.time import utc_now
from src.database.models import ImportJob, SystemUser, Organization, PlatformOrganizationStatus


def dispatch_once(factory=None, schedule_fn=None):
    """Privileged discovery reads metadata only; work uses independent tenant sessions."""
    settings = get_settings(); now = utc_now()
    active_states = ("queued","running","interrupted")
    with (factory or db.SessionLocal)() as discovery:
        eligible = exists(select(SystemUser.id).where(SystemUser.id==ImportJob.actor_id,
            SystemUser.organization_id==ImportJob.organization_id, SystemUser.role=="admin", SystemUser.is_active.is_(True),
            SystemUser.auth_user_id.is_not(None) if settings.auth_mode=="supabase" else True)) & ~exists(select(PlatformOrganizationStatus.organization_id).where(
            PlatformOrganizationStatus.organization_id==ImportJob.organization_id, PlatformOrganizationStatus.is_active.is_(False)))
        candidates = discovery.query(ImportJob.id, ImportJob.organization_id, ImportJob.actor_id,
                                     ImportJob.state, ImportJob.updated_at).filter(or_(
            and_(ImportJob.state.in_(active_states), ImportJob.updated_at <= now-timedelta(days=settings.import_upload_retention_days)),
            and_(eligible, or_(ImportJob.state=="queued", and_(ImportJob.state.in_(("running","interrupted")), ImportJob.updated_at <= now-timedelta(seconds=60)))),
            and_(ImportJob.state!="purged", ImportJob.updated_at <= now-timedelta(days=settings.import_result_retention_days))
        )).order_by(ImportJob.updated_at, ImportJob.id).limit(200).all()
        actors = {p.id:(p.organization_id,p.role,p.is_active,p.auth_user_id) for p in discovery.query(SystemUser.id,SystemUser.organization_id,SystemUser.role,SystemUser.is_active,SystemUser.auth_user_id).filter(SystemUser.id.in_([row.actor_id for row in candidates]))}
    scheduled = 0
    for candidate in candidates:
        actor = actors.get(candidate.actor_id)
        context = OrganizationContext(candidate.organization_id, candidate.actor_id, "admin", actor[3] if actor else None)
        make_session = factory or (lambda:session_for(context))
        try:
            if candidate.state in active_states and candidate.updated_at <= now-timedelta(days=settings.import_upload_retention_days):
                with local_lock, make_session() as session:
                    cancel_job(session, context, candidate.id, expired=True, system=True)
                continue
            if candidate.state not in active_states:
                with local_lock, make_session() as session: purge_job(session, context, candidate.id, system=True)
                continue
            if not actor or actor[0]!=context.organization_id or actor[1]!="admin" or not actor[2] or (settings.auth_mode=="supabase" and not actor[3]):
                continue
            if candidate.state!="queued" and candidate.updated_at > now-timedelta(seconds=60): continue
            with local_lock, make_session() as session:
                session.query(Organization).filter_by(id=context.organization_id).with_for_update().one()
                job = session.query(ImportJob).filter_by(organization_id=context.organization_id,id=candidate.id).with_for_update().first()
                if not job or job.state not in active_states: continue
                if job.state!="queued" and job.updated_at > now-timedelta(seconds=60): continue
                if job.state=="interrupted":
                    job.state="queued"; job.error=None; session.commit()
            if (schedule_fn or schedule)(context,candidate.id): scheduled += 1
        except HTTPException as exc:
            if exc.status_code not in (404, 409):
                raise
            # Another API process may finish/cancel the candidate after discovery.
            continue
        except SQLAlchemyError:
            # Isolate a failing tenant; the next dispatcher tick retries it.
            continue
    return scheduled


@asynccontextmanager
async def lifespan(application):
    stop = Event(); thread = None
    if get_settings().import_dispatcher_enabled:
        def loop():
            while not stop.is_set():
                try:
                    dispatch_once()
                    dispatch_synthetic_reviews()
                    application.state.import_dispatcher_error = False
                except SQLAlchemyError:
                    application.state.import_dispatcher_error = True
                stop.wait(get_settings().import_dispatch_interval_seconds)
        thread = Thread(target=loop, name="myhr-import-dispatcher", daemon=True)
        thread.start()
    try: yield
    finally:
        stop.set()
        if thread: thread.join(timeout=2)
