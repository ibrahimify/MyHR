"""Tenant-scoped job title endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.context import OrganizationContext, get_authorized_session, get_organization_context
from app.schemas.titles import TitleCreate, TitleDetail, TitleList, TitleUpdate
from src.services.title_service import (
    TitleActor,
    TitleConflictError,
    TitleNotFoundError,
    TitleValidationError,
    create_title,
    delete_title,
    list_titles,
    update_title,
)


def title_admin(context: OrganizationContext = Depends(get_organization_context)):
    if context.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators can manage job titles.")
    return context


router = APIRouter(prefix="/api/titles", tags=["job titles"], dependencies=[Depends(title_admin)])


def _actor(context: OrganizationContext) -> TitleActor:
    return TitleActor(context.organization_id, context.user_id, context.role)


def _raise_http_error(exc: Exception) -> None:
    if isinstance(exc, TitleNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, TitleConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, TitleValidationError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    raise exc


@router.get("", response_model=TitleList)
def title_list(
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    items = list_titles(session, context.organization_id)
    return {"items": items, "total": len(items)}


@router.post("", response_model=TitleDetail, status_code=status.HTTP_201_CREATED)
def title_create(
    payload: TitleCreate,
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    try:
        return create_title(session, _actor(context), payload.model_dump(mode="python", exclude_unset=True))
    except (TitleNotFoundError, TitleConflictError, TitleValidationError) as exc:
        _raise_http_error(exc)


@router.patch("/{title_id}", response_model=TitleDetail)
def title_update(
    title_id: int,
    payload: TitleUpdate,
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    try:
        return update_title(
            session,
            _actor(context),
            title_id,
            payload.model_dump(mode="python", exclude_unset=True),
        )
    except (TitleNotFoundError, TitleConflictError, TitleValidationError) as exc:
        _raise_http_error(exc)


@router.delete("/{title_id}", status_code=status.HTTP_204_NO_CONTENT)
def title_delete(
    title_id: int,
    session: Session = Depends(get_authorized_session),
    context: OrganizationContext = Depends(get_organization_context),
):
    try:
        delete_title(session, _actor(context), title_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except (TitleNotFoundError, TitleConflictError, TitleValidationError) as exc:
        _raise_http_error(exc)
