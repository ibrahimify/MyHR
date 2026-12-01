"""Separate platform operator API and consent-based first-admin onboarding."""
import re
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.context import verify_access_token
from app.db import get_identity_session
from app import platform_admin as service
from src.database.models import Organization, PlatformAudit, PlatformOrganizationStatus, SystemUser

router = APIRouter(prefix='/api/platform', tags=['platform administration'])


def operator(claims=Depends(verify_access_token), session: Session=Depends(get_identity_session)):
    return service.require_operator(session,claims)


class InvitationFields(BaseModel):
    model_config = ConfigDict(extra='forbid')
    admin_email: str = Field(min_length=3,max_length=255)
    admin_name: str = Field(min_length=1,max_length=255)

    @field_validator('admin_email')
    @classmethod
    def email(cls,value):
        value=value.strip().lower()
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',value): raise ValueError('Enter a valid email address.')
        return value

    @field_validator('admin_name')
    @classmethod
    def normalize_admin_name(cls,value):
        value=value.strip()
        if not value: raise ValueError('Name is required.')
        return value


class OrganizationInput(InvitationFields):
    name: str = Field(min_length=1,max_length=255)
    slug: str = Field(min_length=2,max_length=100,pattern=r'^[a-z0-9]+(?:-[a-z0-9]+)*$')

    @field_validator('name')
    @classmethod
    def organization_name(cls,value):
        value=value.strip()
        if not value: raise ValueError('Organization name is required.')
        return value


class StatusInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    is_active: bool
    revision: int = Field(ge=0)


class TokenInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    token: str = Field(min_length=40,max_length=64,pattern=r'^[A-Za-z0-9_-]+$')


@router.get('/me')
def me(response: Response, actor=Depends(operator)):
    response.headers['Cache-Control']='no-store'
    return {'platform_operator':True}


@router.get('/organizations')
def organizations(response: Response, page: int=Query(default=1,ge=1), page_size: int=Query(default=20,ge=1,le=50),
                  actor=Depends(operator), session: Session=Depends(get_identity_session)):
    response.headers['Cache-Control']='no-store'
    total=session.query(Organization.id).count()
    counts=(session.query(SystemUser.organization_id,func.count(SystemUser.id).label('count'))
            .filter(SystemUser.role=='admin',SystemUser.is_active.is_(True),SystemUser.auth_user_id.is_not(None))
            .group_by(SystemUser.organization_id).subquery())
    rows=(session.query(Organization,PlatformOrganizationStatus,func.coalesce(counts.c.count,0))
          .outerjoin(PlatformOrganizationStatus,PlatformOrganizationStatus.organization_id==Organization.id)
          .outerjoin(counts,counts.c.organization_id==Organization.id)
          .order_by(Organization.id).offset((page-1)*page_size).limit(page_size).all())
    items=[dict(id=org.id,name=org.name,slug=org.slug,is_active=bool(state.is_active) if state else True,
                revision=state.revision if state else 0,linked_active_admins=count,created_at=org.created_at)
           for org,state,count in rows]
    return {'items':items, 'total':total,'page':page,'page_size':page_size}


@router.post('/organizations',status_code=201)
def create(body: OrganizationInput,response: Response,actor=Depends(operator),session: Session=Depends(get_identity_session)):
    response.headers['Cache-Control']='no-store'
    return service.create_organization(session,actor,body.model_dump())


@router.post('/organizations/{organization_id}/invitations',status_code=201)
def invite(organization_id: int,body: InvitationFields,response: Response,actor=Depends(operator),session: Session=Depends(get_identity_session)):
    response.headers['Cache-Control']='no-store'
    return service.issue_invitation(session,actor,organization_id,body.admin_email,body.admin_name)


@router.patch('/organizations/{organization_id}/status')
def status_change(organization_id: int,body: StatusInput,response: Response,actor=Depends(operator),session: Session=Depends(get_identity_session)):
    response.headers['Cache-Control']='no-store'
    return service.set_status(session,actor,organization_id,body.is_active,body.revision)


@router.get('/audit')
def audit(response: Response,page: int=Query(default=1,ge=1),page_size: int=Query(default=20,ge=1,le=50),
          actor=Depends(operator),session: Session=Depends(get_identity_session)):
    response.headers['Cache-Control']='no-store'
    query=session.query(PlatformAudit); total=query.count()
    rows=query.order_by(PlatformAudit.created_at.desc(),PlatformAudit.id.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {'items':[dict(id=x.id,actor_subject=x.actor_subject,organization_id=x.organization_id,action=x.action,detail=x.detail,created_at=x.created_at) for x in rows], 'total':total,'page':page,'page_size':page_size}


@router.post('/invitations/{invitation_id}/accept')
def accept(invitation_id: UUID,body: TokenInput,response: Response,claims=Depends(verify_access_token),session: Session=Depends(get_identity_session)):
    response.headers['Cache-Control']='no-store'
    return service.accept_invitation(session,claims,str(invitation_id),body.token)
