"""Authenticated dashboard and administrator report exports."""
from typing import Literal
from datetime import date
import json
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from src.core.i18n import language_context
from app.context import OrganizationContext, get_authorized_session, get_organization_context
from app.routers.recognition import _actor
from src.database.connection import log_action
from src.services.web_reporting_service import dashboard, report_options, report, csv_export, pdf_export, ReportError
from src.services.dashboard_timeline import dashboard_timeline
from src.services.dashboard_analytics import promotion_trend, organization_distribution

router = APIRouter(prefix="/api", tags=["dashboard and reports"])


def admin(context):
    if context.role != "admin":
        raise HTTPException(status_code=403, detail="Only administrators can access reports.")


@router.get("/dashboard")
def get_dashboard(response: Response, session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Authorization"
    return dashboard(session, context.organization_id)


@router.get("/dashboard/timeline")
def get_dashboard_timeline(response: Response, period: Literal["week", "month", "year", "ytd"] = "month",
                           session: Session = Depends(get_authorized_session),
                           context: OrganizationContext = Depends(get_organization_context)):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return dashboard_timeline(session, context.organization_id, period)


@router.get("/dashboard/promotion-trend")
def get_promotion_trend(response: Response, period: Literal["week", "month", "year", "ytd", "custom"] = "month",
                        start: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
                        end: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
                        session: Session = Depends(get_authorized_session), context=Depends(get_organization_context)):
    try:
        result = promotion_trend(session, context.organization_id, period,
                                 date.fromisoformat(start) if start else None,
                                 date.fromisoformat(end) if end else None)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    response.headers["Cache-Control"] = "no-store"
    return result


@router.get("/dashboard/organization-distribution")
def get_organization_distribution(response: Response, level: Literal["division", "department", "unit", "team"] = "division",
                                  session: Session = Depends(get_authorized_session), context=Depends(get_organization_context)):
    response.headers["Cache-Control"] = "no-store"
    return organization_distribution(session, context.organization_id, level)


@router.get("/reports/options")
def options(session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    admin(context)
    return report_options(session, context.organization_id)


@router.get("/reports/yearly")
def yearly(response: Response, year: int = Query(ge=1900, le=9998), report_type: Literal["full", "executive", "audit"] = "full",
           org_unit_id: int | None = Query(default=None, gt=0), title_id: int | None = Query(default=None, gt=0),
           status: Literal["active", "inactive"] | None = None, language: Literal["en", "hu", "ar"] = "en", format: Literal["json", "csv", "pdf"] = "json",
           session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    with language_context(language):
        admin(context)
        response.headers["Cache-Control"] = "no-store"
        try:
            data = report(session, context.organization_id, year, report_type, org_unit_id, title_id, status)
        except ReportError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
        if format in ("csv", "pdf"):
            content = csv_export(data) if format == "csv" else pdf_export(data)
            actor = _actor(session, context)
            log_action(session, action="settings.export_yearly_report", performed_by_id=actor.user_id,
                       organization_id=context.organization_id, target_table="yearly_report", target_id=title_id,
                       description=f"Yearly workforce report exported to {format.upper()}: {year}",
                       after_value=json.dumps({"year": year, "report_type": report_type, "format": format, "language": language,
                                               "org_unit_id": org_unit_id, "title_id": title_id, "status": status}))
            session.commit()
            media_type = "text/csv; charset=utf-8" if format == "csv" else "application/pdf"
            return Response(content, media_type=media_type, headers=headers | {"Content-Disposition": f'attachment; filename="myhr-{year}-{report_type}.{format}"'})
        return data
