"""Synthetic anomaly demonstration; no personnel records are inputs or targets."""
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from src.core.i18n import language_context
from app.context import get_authorized_session, get_organization_context
from app.config import get_settings
from app.synthetic_reviews import create_job, get_job, job_data, start, purge, local_lock
from app.synthetic_review_export import csv_report, pdf_report
from src.database.models import SyntheticReviewJob

router = APIRouter(prefix="/api/synthetic-reviews", tags=["synthetic review"])


def admin(context=Depends(get_organization_context)):
    if context.role != "admin":
        raise HTTPException(403, "Only administrators can run synthetic reviews.")
    return context


class ReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_index: Literal[0, 1, 2]


@router.get("/policy")
def policy(response: Response, context=Depends(admin)):
    response.headers["Cache-Control"] = "no-store"
    return {"automatic_recovery": get_settings().import_dispatcher_enabled, "lease_minutes": 10}


@router.get("/scenarios")
def scenarios(response: Response, context=Depends(admin)):
    from dataclasses import asdict
    from src.services.anomaly_detection.demo_pipeline import demo_scenario_options
    response.headers["Cache-Control"] = "no-store"
    return [asdict(item) for item in demo_scenario_options()]


@router.get("")
def jobs(response: Response, context=Depends(admin), session: Session=Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    rows = session.query(SyntheticReviewJob).filter_by(organization_id=context.organization_id).filter(SyntheticReviewJob.state != "purged").order_by(SyntheticReviewJob.created_at.desc(), SyntheticReviewJob.id).limit(20).all()
    return [job_data(job) for job in rows]


@router.post("", status_code=202)
def submit(body: ReviewInput, response: Response, context=Depends(admin), session: Session=Depends(get_authorized_session)):
    with local_lock:
        job = create_job(session, context, body.scenario_index)
    try: start(context, job.id)
    except HTTPException as exc:
        session.expire_all()
        current = get_job(session, context.organization_id, job.id)
        if exc.status_code != 503 and not (exc.status_code == 409 and current.state in ("running", "completed")):
            raise
    session.expire_all(); job = get_job(session, context.organization_id, job.id)
    response.headers["Cache-Control"] = "no-store"
    return job_data(job)


@router.get("/{job_id}")
def status(job_id: UUID, response: Response, context=Depends(admin), session: Session=Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    job = get_job(session, context.organization_id, str(job_id))
    if job.state == "purged": raise HTTPException(404, "Synthetic review job not found.")
    return job_data(job, True)


@router.post("/{job_id}/resume", status_code=202)
def resume(job_id: UUID, response: Response, context=Depends(admin), session: Session=Depends(get_authorized_session)):
    # Check tenant visibility before touching the worker scheduler.
    get_job(session, context.organization_id, str(job_id))
    session.rollback()
    start(context, str(job_id)); session.expire_all()
    response.headers["Cache-Control"] = "no-store"
    return job_data(get_job(session, context.organization_id, str(job_id)))


@router.post("/{job_id}/purge")
def remove(job_id: UUID, response: Response, context=Depends(admin), session: Session=Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    with local_lock:
        return job_data(purge(session, context, str(job_id)))


@router.get("/{job_id}/export")
def export(job_id: UUID, format: Literal["csv", "pdf"] = "csv", language: Literal["en", "hu", "ar"] = "en", context=Depends(admin), session: Session=Depends(get_authorized_session)):
    job = get_job(session, context.organization_id, str(job_id))
    if job.state != "completed" or not job.result_json:
        raise HTTPException(404, "Completed synthetic review not found.")
    result = job_data(job, True)["result"]
    with language_context(language):
        content = csv_report(result) if format == "csv" else pdf_report(result)
    media = "text/csv" if format == "csv" else "application/pdf"
    return Response(content, media_type=media, headers={"Cache-Control":"no-store", "X-Content-Type-Options":"nosniff", "Content-Disposition":f'attachment; filename="myhr-synthetic-review.{format}"'})
