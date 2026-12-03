"""Administrator audit inspection; explicit tenant predicates supplement RLS."""
import json
from tempfile import SpooledTemporaryFile
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask

from src.core.i18n import language_context
from app.context import OrganizationContext, get_authorized_session, get_organization_context
from app.routers.recognition import _actor
from src.database.connection import log_action
from src.database.models import AuditLog
from src.services.audit_service import query_events, serialize, write_csv, metadata
from src.services.audit_pdf import write_pdf

router = APIRouter(prefix="/api/audit", tags=["audit inspection"])


def admin(context: OrganizationContext = Depends(get_organization_context)):
    if context.role != "admin":
        raise HTTPException(403, "Only administrators can inspect audit logs.")
    return context


def filters(search: str = Query(default="", max_length=200),
            category: Literal["employee", "promotion", "commendation", "sanction", "import", "settings", "hierarchy", "salary", "other"] | None = None,
            actor: str | None = Query(default=None, max_length=100), target: str | None = Query(default=None, max_length=100),
            date_range: Literal["all", "today", "last_7", "last_30", "this_year"] = "all",
            start: date | None = None, end: date | None = None):
    if end and (end.year == 9999 or start and end < start):
        raise HTTPException(422, "Invalid date range.")
    return dict(search=search, category=category, actor=actor, target=target, date_range=date_range, start=start, end=end)


@router.get("")
def events(response: Response, page: int = Query(default=1, ge=1, le=100000), page_size: int = Query(default=50, ge=1, le=100),
           values: dict = Depends(filters), context=Depends(admin), session: Session = Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    query = query_events(session, context.organization_id, **values)
    return dict(items=[serialize(row) for row in query.offset((page-1)*page_size).limit(page_size)],
                total=query.count(), page=page, page_size=page_size)


@router.get("/export")
def export(format: Literal["csv", "pdf"] = "csv", language: Literal["en", "hu", "ar"] = "en", values: dict = Depends(filters), context=Depends(admin),
           session: Session = Depends(get_authorized_session)):
    query = query_events(session, context.organization_id, **values)
    # One SELECT/cursor provides a consistent statement snapshot, excludes the
    # later export event and fetches only 200 ORM rows at a time. Finish before
    # committing the audit record or sending bytes; no live DB cursor during download.
    stream = SpooledTemporaryFile(max_size=1_000_000, mode="w+b")
    try:
        rows = query.yield_per(200)
        with language_context(language):
            count = write_csv(rows, stream) if format == "csv" else write_pdf(rows, stream, serialize)
        actor = _actor(session, context)
        log_action(session, action="audit.export" if format == "csv" else "audit.export_pdf",
                   organization_id=context.organization_id, performed_by_id=actor.user_id, target_table="audit_log",
                   description=f"Audit log exported to {format.upper()}: {count} events",
                   after_value=json.dumps({"filters": values, "count": count, "format": format, "language": language}, default=str))
        session.commit(); stream.seek(0)
    except BaseException:
        stream.close(); raise
    def chunks():
        try:
            while content := stream.read(65536): yield content
        finally: stream.close()
    return StreamingResponse(chunks(), background=BackgroundTask(stream.close), media_type="text/csv" if format == "csv" else "application/pdf",
                    headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                             "Content-Disposition": f'attachment; filename="myhr-audit.{format}"'})


@router.get("/metadata")
def overview(response: Response, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    return metadata(session, context.organization_id)


@router.get("/{event_id}")
def event(event_id: int, response: Response, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    row = session.query(AuditLog).filter_by(organization_id=context.organization_id, id=event_id).first()
    if row is None:
        raise HTTPException(404, "Audit event not found.")
    response.headers["Cache-Control"] = "no-store"
    return serialize(row, True)
