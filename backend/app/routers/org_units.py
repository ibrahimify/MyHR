"""Tenant-scoped organization unit endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.context import OrganizationContext, get_authorized_session, get_organization_context
from app.schemas.org_units import (
    OrgUnitCreate,
    OrgUnitDetail,
    OrgUnitList,
    OrgUnitOptions,
    OrgUnitUpdate,
)
from src.services.org_unit_service import (
    OrgUnitActor,
    OrgUnitConflictError,
    OrgUnitNotFoundError,
    OrgUnitValidationError,
    create_org_unit,
    delete_org_unit,
    get_org_unit_options,
    list_org_units,
    update_org_unit,
)


router = APIRouter(prefix="/api/org-units", tags=["organization units"])


@router.get("/people")
def organization_people(response: Response, session: Session = Depends(get_authorized_session),
                        context: OrganizationContext = Depends(get_organization_context)):
    from src.database.models import Employee, OrgUnit
    rows = session.query(Employee).filter_by(organization_id=context.organization_id).order_by(Employee.id).all()
    ids = {row.id for row in rows}
    units = {row.id for row in session.query(OrgUnit.id).filter_by(organization_id=context.organization_id)}
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Authorization"
    return {"items": [dict(id=row.id, name=row.full_name, position=row.position,
                            org_unit_id=row.org_unit_id if row.org_unit_id in units else None,
                            reports_to_id=row.reports_to_id if row.reports_to_id in ids else None) for row in rows]}


def _actor(context: OrganizationContext) -> OrgUnitActor:
    return OrgUnitActor(context.organization_id, context.user_id, context.role)


def _raise_http_error(exc: Exception) -> None:
    if isinstance(exc, OrgUnitNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, OrgUnitConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, OrgUnitValidationError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    raise exc


@router.get("", response_model=OrgUnitList)
def org_unit_list(
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    items = list_org_units(session, context.organization_id)
    return {"items": items, "total": len(items)}


@router.get("/options", response_model=OrgUnitOptions)
def org_unit_options(
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    return get_org_unit_options(session, context.organization_id)


@router.post("", response_model=OrgUnitDetail, status_code=status.HTTP_201_CREATED)
def org_unit_create(
    payload: OrgUnitCreate,
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    try:
        return create_org_unit(session, _actor(context), payload.model_dump(mode="python"))
    except (OrgUnitNotFoundError, OrgUnitConflictError, OrgUnitValidationError) as exc:
        _raise_http_error(exc)

@router.patch("/{unit_id}", response_model=OrgUnitDetail)
def org_unit_update(
    unit_id: int,
    payload: OrgUnitUpdate,
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    try:
        return update_org_unit(
            session,
            _actor(context),
            unit_id,
            payload.model_dump(mode="python", exclude_unset=True),
        )
    except (OrgUnitNotFoundError, OrgUnitConflictError, OrgUnitValidationError) as exc:
        _raise_http_error(exc)


@router.delete("/{unit_id}", status_code=status.HTTP_204_NO_CONTENT)
def org_unit_delete(
    unit_id: int,
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    try:
        delete_org_unit(session, _actor(context), unit_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except (OrgUnitNotFoundError, OrgUnitConflictError, OrgUnitValidationError) as exc:
        _raise_http_error(exc)
