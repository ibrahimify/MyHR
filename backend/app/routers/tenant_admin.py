"""Organization settings and tenant profile administration."""
from datetime import datetime
from typing import Literal
from uuid import UUID
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from app.context import get_authorized_session, get_organization_context, verify_access_token
from app.db import get_identity_session
from app.routers.audit import admin
from app.tenant_admin import settings_data, save_settings, save_user, user_data, create_invitation, accept_invitation
from src.database.models import SystemUser

router = APIRouter(prefix="/api/settings", tags=["organization settings"])


class SettingsInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=255)
    subtitle: str = Field(min_length=1, max_length=255)
    address: str = Field(max_length=1000)
    fiscal_start: str = Field(pattern=r"^\d{2}-\d{2}$")
    timezone: str = Field(min_length=1, max_length=100)
    revision: int = Field(ge=0)

    @field_validator("fiscal_start")
    @classmethod
    def valid_fiscal_start(cls, value):
        try: datetime.strptime("2000-" + value, "%Y-%m-%d")
        except ValueError as exc: raise ValueError("Fiscal start must be a valid MM-DD date.") from exc
        return value

    @field_validator("timezone")
    @classmethod
    def valid_timezone(cls, value):
        try: ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as exc: raise ValueError("Use a valid IANA timezone.") from exc
        return value


class UserInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    full_name: str = Field(min_length=1, max_length=255)
    role: Literal["admin", "hr_officer"]
    is_active: bool
    revision: str = Field(pattern=r"^[0-9a-f]{64}$")


class InvitationInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    email: str = Field(min_length=3, max_length=255)
    full_name: str = Field(min_length=1, max_length=255)
    role: Literal["admin", "hr_officer"]

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",value): raise ValueError("Invalid email.")
        return value.lower()


class RedemptionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=40, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


@router.post("/invitations", status_code=201)
def invite(body: InvitationInput, response: Response, context=Depends(admin), session: Session=Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    return create_invitation(session, context, body.model_dump())


@router.post("/invitations/{invitation_id}/accept")
def accept(invitation_id: UUID, body: RedemptionInput, response: Response,
           claims=Depends(verify_access_token), session: Session=Depends(get_identity_session)):
    response.headers["Cache-Control"] = "no-store"
    return accept_invitation(session, claims, str(invitation_id), body.token)


@router.get("/branding")
def branding(response: Response, context=Depends(get_organization_context), session: Session=Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    values = settings_data(session, context.organization_id)
    return {"name": values["name"], "subtitle": values["subtitle"]}


@router.get("")
def get_settings(response: Response, context=Depends(admin), session: Session=Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    return settings_data(session, context.organization_id)


@router.put("")
def update_settings(body: SettingsInput, response: Response, context=Depends(admin), session: Session=Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    return save_settings(session, context, body.model_dump())


@router.get("/users")
def users(response: Response, context=Depends(admin), session: Session=Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    rows = session.query(SystemUser).filter(SystemUser.organization_id==context.organization_id,
        SystemUser.role.in_(["admin", "hr_officer"])).order_by(SystemUser.username, SystemUser.id).all()
    return {"items": [user_data(row) for row in rows]}


@router.put("/users/{user_id}")
def update_user(user_id: int, body: UserInput, response: Response, context=Depends(admin), session: Session=Depends(get_authorized_session)):
    if user_id < 1: raise HTTPException(404, "User not found.")
    response.headers["Cache-Control"] = "no-store"
    return save_user(session, context, user_id, body.model_dump())
