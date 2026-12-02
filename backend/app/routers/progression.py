"""Explicit human approvals backed by tenant-scoped shared services."""
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.context import OrganizationContext, get_authorized_session, get_organization_context
from app.routers.recognition import _actor
from src.services.progression_service import ProgressionError, preview, workspace, approve, update_rule
from src.services.recognition_service import RecognitionError

router = APIRouter(prefix="/api/progression", tags=["promotions and salary progression"])


class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    notes: str = Field(default="", max_length=2000)


class RuleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    base_months: int = Field(ge=1, le=240)
    salary_increase_pct: float = Field(ge=0, le=100)


class IncrementApproval(Approval):
    employee_id: int = Field(gt=0)


class BatchApproval(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    items: list[IncrementApproval] = Field(min_length=1, max_length=200)


def _call(operation, *args):
    try:
        return operation(*args)
    except (ProgressionError, RecognitionError) as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from exc


@router.get("")
def get_workspace(session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    return _call(workspace, session, context.organization_id)


@router.post("/increments/approve-batch")
def approve_increment_batch(payload: BatchApproval,
                             session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    ids = [row.employee_id for row in payload.items]
    if len(ids) != len(set(ids)):
        raise HTTPException(status_code=422, detail="Select each employee only once.")
    actor = _actor(session, context)
    results = []
    for row in sorted(payload.items, key=lambda item: item.employee_id):
        try:
            approve(session, actor, row.employee_id, "increment", row.revision, row.notes)
            results.append(dict(employee_id=row.employee_id, success=True))
        except (ProgressionError, RecognitionError) as exc:
            results.append(dict(employee_id=row.employee_id, success=False, error=str(exc), status=exc.status))
    return {"items": results}


@router.get("/{kind}/{employee_id}/preview")
def get_preview(kind: Literal["promotion", "increment"], employee_id: int,
                session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    return _call(preview, session, context.organization_id, employee_id, kind)


@router.post("/{kind}/{employee_id}/approve")
def post_approval(kind: Literal["promotion", "increment"], employee_id: int, payload: Approval,
                  session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    return _call(approve, session, _actor(session, context), employee_id, kind, payload.revision, payload.notes)


@router.patch("/rules/{rule_id}")
def patch_rule(rule_id: int, payload: RuleUpdate,
               session: Session = Depends(get_authorized_session), context: OrganizationContext = Depends(get_organization_context)):
    return _call(update_rule, session, _actor(session, context), rule_id, payload.base_months, payload.salary_increase_pct)
