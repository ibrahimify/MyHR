"""Tenant-scoped recognition history, issuance and sanction resolution."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.context import OrganizationContext, get_authorized_session, get_organization_context
from src.database.models import SystemUser
from src.services.recognition_service import (
    RecognitionActor, RecognitionError, employee_options, list_records,
    issue_commendation, issue_sanction, resolve_sanction,
)

router = APIRouter(prefix="/api", tags=["commendations and sanctions"])


class CommendationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    title: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1, max_length=10000)
    category: int = Field(ge=1, le=3)
    employee_ids: list[int] = Field(min_length=1, max_length=500)


class SanctionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    employee_id: int = Field(gt=0)
    sanction_type: Literal["verbal_warning", "written_warning", "suspension", "final_warning"]
    reason: str = Field(min_length=1, max_length=10000)
    delay_months: int = Field(ge=1, le=12)


def _actor(session, context):
    user_id = context.user_id
    if user_id is None:
        # Local mode has no JWT profile; use the isolated demo administrator.
        user = session.query(SystemUser).filter_by(organization_id=context.organization_id,
            role=context.role, is_active=True).order_by(SystemUser.id).first()
        user_id = user.id if user else None
    return RecognitionActor(context.organization_id, user_id, context.role)


def _mutate(operation, session, context, *args):
    try:
        return operation(session, _actor(session, context), *args)
    except RecognitionError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from exc


@router.get("/recognition/options")
def options(session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    return {"items": employee_options(session, context.organization_id)}


@router.get("/commendations")
def commendations(session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    items = list_records(session, context.organization_id, "commendations")
    return {"items": items, "total": len(items)}


@router.get("/sanctions")
def sanctions(session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    items = list_records(session, context.organization_id, "sanctions")
    return {"items": items, "total": len(items)}


@router.post("/commendations", status_code=201)
def commendation_create(payload: CommendationCreate, session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    return _mutate(issue_commendation, session, context, payload.model_dump())


@router.post("/sanctions", status_code=201)
def sanction_create(payload: SanctionCreate, session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    return _mutate(issue_sanction, session, context, payload.model_dump())


@router.post("/sanctions/{sanction_id}/resolve")
def sanction_resolve(sanction_id: int, session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    return _mutate(resolve_sanction, session, context, sanction_id)
