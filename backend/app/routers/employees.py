"""Tenant-scoped employee endpoints."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.context import (
    OrganizationContext,
    get_authorized_session,
    get_organization_context,
)
from app.schemas.employees import (
    EmployeeAdminDetail,
    EmployeeCreate,
    EmployeeDeleteConfirmation,
    EmployeeListPage,
    EmployeeOptions,
    EmployeeSummary,
    EmployeeUpdate,
    EmployeeWorkDetail,
)
from src.database.connection import calculate_months_remaining, calculate_sub_race
from src.services.tenant_scope import tenant_scope
from src.services.employee_service import (
    EmployeeActor,
    EmployeeConflictError,
    EmployeeNotFoundError,
    EmployeePermissionError,
    EmployeeValidationError,
    create_employee,
    delete_employee,
    get_employee_options,
    get_employee,
    list_employees,
    update_employee,
)


router = APIRouter(prefix="/api/employees", tags=["employees"])


@router.get("/export.csv")
def employee_csv(language: Literal["en", "hu", "ar"] = "en", session: Session = Depends(get_authorized_session),
                 context: OrganizationContext = Depends(get_organization_context)):
    if context.role != "admin":
        raise HTTPException(403, "Only administrators can export the employee directory.")
    from src.services.employee_export import directory_csv
    from src.database.connection import log_action
    import json
    content, count = directory_csv(session, context.organization_id, language)
    log_action(session, "settings.export_employees", performed_by_id=context.user_id, organization_id=context.organization_id,
               target_table="employee", description="Employee directory CSV exported",
               after_value=json.dumps({"rows": count, "language": language}))
    session.commit()
    return Response(content, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="myhr-employees.csv"',
                             "Cache-Control": "private, no-store", "Vary": "Authorization", "X-Content-Type-Options": "nosniff"})

from app.schemas.performance import PerformanceInput, PerformanceOutput, PerformancePage, PerformanceTrendPoint
from src.services.performance_service import list_performance, save_performance, performance_trend
from src.services.employee_history_service import employee_history
from pydantic import BaseModel
from datetime import datetime


@router.get("/{employee_id}/performance/trend", response_model=list[PerformanceTrendPoint])
def employee_performance_trend(employee_id: int, response: Response, session: Session = Depends(get_authorized_session),
                               context: OrganizationContext = Depends(get_organization_context)):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Authorization"
    try:
        return performance_trend(session, _actor(context), employee_id)
    except EmployeeNotFoundError as exc:
        _raise_http_error(exc)


class EmployeeHistoryItem(BaseModel):
    id: int
    occurred_at: datetime
    heading: str
    detail: str
    notes: str | None
    from_title_name: str | None = None
    to_title_name: str | None = None
    basis: str | None = None
    months_taken: int | None = None
    title: str | None = None
    reference: str | None = None
    category: int | None = None
    months_impact: int | None = None
    sanction_type: str | None = None
    delay_months: int | None = None
    is_resolved: bool | None = None


class EmployeeHistoryPage(BaseModel):
    total: int
    items: list[EmployeeHistoryItem]


@router.get("/{employee_id}/history/{kind}", response_model=EmployeeHistoryPage)
def employee_history_list(employee_id: int, kind: Literal["promotions", "commendations", "sanctions"],
                          page: int = Query(default=1, ge=1), page_size: int = Query(default=25, ge=1, le=100),
                          session: Session = Depends(get_authorized_session),
                          context: OrganizationContext = Depends(get_organization_context)):
    try:
        return employee_history(session, context.organization_id, employee_id, kind, page, page_size)
    except EmployeeNotFoundError as exc:
        _raise_http_error(exc)


@router.get("/{employee_id}/performance", response_model=PerformancePage)
def performance_history(employee_id: int, page: int = Query(default=1, ge=1),
                        page_size: int = Query(default=25, ge=1, le=100),
                        session: Session = Depends(get_authorized_session),
                        context: OrganizationContext = Depends(get_organization_context)):
    try:
        return list_performance(session, _actor(context), employee_id, page, page_size)
    except EmployeeNotFoundError as exc:
        _raise_http_error(exc)


@router.post("/{employee_id}/performance", response_model=PerformanceOutput, status_code=201)
def performance_create(employee_id: int, body: PerformanceInput,
                       session: Session = Depends(get_authorized_session),
                       context: OrganizationContext = Depends(get_organization_context)):
    return _save_review(session, context, employee_id, body)


@router.put("/{employee_id}/performance/{record_id}", response_model=PerformanceOutput)
def performance_update(employee_id: int, record_id: int, body: PerformanceInput,
                       session: Session = Depends(get_authorized_session),
                       context: OrganizationContext = Depends(get_organization_context)):
    return _save_review(session, context, employee_id, body, record_id)


def _save_review(session, context, employee_id, body, record_id=None):
    try:
        actor = _actor(context)
        if context.user_id is None and context.auth_user_id is None:
            from app.config import get_settings
            from src.database.models import SystemUser
            if get_settings().auth_mode == "local":
                user = session.query(SystemUser).filter_by(
                    organization_id=context.organization_id, role=context.role, is_active=True,
                ).order_by(SystemUser.id).first()
                actor = EmployeeActor(context.organization_id, user.id if user else None, context.role)
        return save_performance(session, actor, employee_id, body.model_dump(), record_id)
    except (EmployeeNotFoundError, EmployeeConflictError, EmployeePermissionError) as exc:
        _raise_http_error(exc)


def _actor(context: OrganizationContext) -> EmployeeActor:
    return EmployeeActor(context.organization_id, context.user_id, context.role)


def _detail(employee, context: OrganizationContext, race: dict | None = None) -> dict:
    schema = EmployeeAdminDetail if context.role == "admin" else EmployeeWorkDetail
    detail = schema.model_validate(employee).model_dump(mode="json")
    detail.update(
        title_name=f"{employee.title.name} - {employee.title.label}",
        title_currency=employee.title.currency,
        org_unit_name=employee.org_unit.name if employee.org_unit else None,
        reports_to_name=employee.reports_to.full_name if employee.reports_to else None,
    )
    if race is not None:
        detail["race"] = race
    return detail


def _raise_http_error(exc: Exception) -> None:
    if isinstance(exc, EmployeeNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, EmployeeConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, EmployeePermissionError):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    if isinstance(exc, EmployeeValidationError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    raise exc


@router.get("", response_model=EmployeeListPage)
def employee_list(
    search: str | None = Query(default=None, max_length=100),
    employee_status: Literal["active", "inactive", "on_leave", "terminated"] | None = Query(
        default=None, alias="status"
    ),
    org_unit_id: int | None = Query(default=None, gt=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    rows, total = list_employees(
        session,
        context.organization_id,
        search=search,
        status=employee_status,
        org_unit_id=org_unit_id,
        page=page,
        page_size=page_size,
    )
    return EmployeeListPage(
        page=page,
        page_size=page_size,
        total=total,
        items=[EmployeeSummary.model_validate(row).model_copy(update={
            "title_name": row.title.name if row.title and row.title.organization_id == context.organization_id else None,
            "org_unit_name": row.org_unit.name if row.org_unit and row.org_unit.organization_id == context.organization_id else None,
        }) for row in rows],
    )


@router.get("/options", response_model=EmployeeOptions)
def employee_options(
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    return {
        **get_employee_options(session, context.organization_id),
        "can_edit_admin_fields": context.role == "admin",
    }


@router.get("/{employee_id}", response_model=EmployeeAdminDetail | EmployeeWorkDetail)
def employee_detail(
    employee_id: int,
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    try:
        with tenant_scope(session, context.organization_id):
            employee = get_employee(session, context.organization_id, employee_id)
            race = calculate_months_remaining(employee, session)
            race.update(calculate_sub_race(employee, session))
            return _detail(employee, context, race=race)
    except (
        EmployeeNotFoundError,
        EmployeePermissionError,
        EmployeeValidationError,
        EmployeeConflictError,
    ) as exc:
        _raise_http_error(exc)


@router.post("", response_model=EmployeeAdminDetail | EmployeeWorkDetail, status_code=status.HTTP_201_CREATED)
def employee_create(
    payload: EmployeeCreate,
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    try:
        employee = create_employee(
            session,
            _actor(context),
            payload.model_dump(mode="python"),
        )
        return _detail(employee, context)
    except (
        EmployeeNotFoundError,
        EmployeePermissionError,
        EmployeeValidationError,
        EmployeeConflictError,
    ) as exc:
        _raise_http_error(exc)


@router.patch("/{employee_id}", response_model=EmployeeAdminDetail | EmployeeWorkDetail)
def employee_update(
    employee_id: int,
    payload: EmployeeUpdate,
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    try:
        employee = update_employee(
            session,
            _actor(context),
            employee_id,
            payload.model_dump(mode="python", exclude_unset=True),
        )
        return _detail(employee, context)
    except (
        EmployeeNotFoundError,
        EmployeePermissionError,
        EmployeeValidationError,
        EmployeeConflictError,
    ) as exc:
        _raise_http_error(exc)


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def employee_delete(
    employee_id: int,
    payload: EmployeeDeleteConfirmation,
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    if context.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators can delete employees.")
    try:
        delete_employee(session, _actor(context), employee_id, payload.employee_reference)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except (EmployeeNotFoundError, EmployeePermissionError, EmployeeValidationError, EmployeeConflictError) as exc:
        _raise_http_error(exc)
