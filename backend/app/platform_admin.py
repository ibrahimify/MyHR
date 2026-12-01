"""Platform control plane. No tenant employee data or impersonation is exposed."""
from datetime import timedelta
import hashlib
import json
import secrets
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.organization_access import organization_is_active
from app.tenant_admin import verified_email, user_data
from src.core.time import utc_now
from src.database.connection import log_action
from src.database.tenant_defaults import seed_default_titles_and_rules
from src.database.models import Organization, PlatformOrganizationStatus, PlatformInvitation, PlatformAudit, SystemUser


def operator_subjects():
    result = set()
    for value in get_settings().platform_admin_subjects.split(','):
        try: result.add(str(UUID(value.strip())))
        except (ValueError, AttributeError): continue
    return result


def verified_subject(claims):
    if not claims or not claims.get('sub'):
        raise HTTPException(401, 'Sign in to a verified account.')
    try: return str(UUID(str(claims['sub'])))
    except (ValueError, TypeError) as exc: raise HTTPException(401, 'Invalid account.') from exc


def require_operator(session, claims):
    subject = verified_subject(claims)
    if subject not in operator_subjects() or not verified_email(session, subject):
        raise HTTPException(403, 'Platform administration is not available for this account.')
    return subject


def audit(session, actor, organization_id, action, detail):
    session.add(PlatformAudit(actor_subject=actor,organization_id=organization_id,action=action,
                              detail=json.dumps(detail, separators=(',', ':'))))


def status_data(session, organization):
    status = session.get(PlatformOrganizationStatus, organization.id)
    linked_admins = session.query(SystemUser.id).filter_by(organization_id=organization.id,role='admin',is_active=True).filter(SystemUser.auth_user_id.is_not(None)).count()
    return dict(id=organization.id,name=organization.name,slug=organization.slug,
                is_active=bool(status.is_active) if status else True,revision=status.revision if status else 0,
                linked_active_admins=linked_admins,created_at=organization.created_at)


def _invitation(session, actor, organization, email, full_name):
    if not organization_is_active(session, organization.id):
        raise HTTPException(409, 'Reactivate the organization before inviting an administrator.')
    if session.query(SystemUser.id).filter_by(organization_id=organization.id,role='admin',is_active=True).filter(SystemUser.auth_user_id.is_not(None)).first():
        raise HTTPException(409, 'This organization already has an active linked administrator.')
    for old in session.query(PlatformInvitation).filter_by(organization_id=organization.id,accepted_at=None,revoked_at=None).with_for_update():
        old.revoked_at = utc_now()
    secret = secrets.token_urlsafe(32)
    invitation = PlatformInvitation(id=str(uuid4()),organization_id=organization.id,
        token_digest=hashlib.sha256(secret.encode()).hexdigest(), email=email, full_name=full_name,
        issued_by=actor, expires_at=utc_now()+timedelta(days=2),created_at=utc_now())
    session.add(invitation)
    audit(session,actor,organization.id,'platform.admin_invite',{'invitation_id':invitation.id,'email':email})
    return dict(id=invitation.id,token=secret,expires_at=invitation.expires_at.isoformat())


def create_organization(session, actor, values):
    if session.query(Organization.id).filter(func.lower(Organization.slug)==values['slug']).first():
        raise HTTPException(409, 'Organization slug is already in use.')
    organization = Organization(name=values['name'],slug=values['slug'])
    session.add(organization)
    try:
        session.flush()
        session.add(PlatformOrganizationStatus(organization_id=organization.id,is_active=True,revision=1,updated_at=utc_now()))
        seed_default_titles_and_rules(session,organization.id)
        audit(session,actor,organization.id,'platform.organization_create',{'name':organization.name,'slug':organization.slug})
        invitation = _invitation(session,actor,organization,values['admin_email'],values['admin_name'])
        session.commit()
    except IntegrityError as exc:
        session.rollback(); raise HTTPException(409,'Organization slug is already in use.') from exc
    return {'organization':status_data(session,organization),'invitation':invitation}


def issue_invitation(session, actor, organization_id, email, full_name):
    organization = session.query(Organization).filter_by(id=organization_id).with_for_update().first()
    if not organization: raise HTTPException(404,'Organization not found.')
    result = _invitation(session,actor,organization,email,full_name)
    session.commit(); return result


def set_status(session, actor, organization_id, active, expected_revision):
    organization = session.query(Organization).filter_by(id=organization_id).with_for_update().first()
    if not organization: raise HTTPException(404,'Organization not found.')
    status = session.get(PlatformOrganizationStatus,organization_id)
    revision = status.revision if status else 0
    if revision != expected_revision: raise HTTPException(409,'Organization status changed. Reload before saving.')
    before = bool(status.is_active) if status else True
    if status is None:
        status = PlatformOrganizationStatus(organization_id=organization_id,revision=0,is_active=True); session.add(status)
    status.is_active=active; status.revision=revision+1; status.updated_at=utc_now()
    audit(session,actor,organization_id,'platform.organization_status',{'before':before,'after':active})
    session.commit(); return status_data(session,organization)


def accept_invitation(session, claims, invitation_id, secret):
    subject = verified_subject(claims)
    email = verified_email(session,subject)
    candidate = session.query(PlatformInvitation.organization_id).filter_by(id=invitation_id).first()
    if not email or not candidate: raise HTTPException(404,'Invitation unavailable.')
    organization = session.query(Organization).filter_by(id=candidate.organization_id).with_for_update().first()
    if not organization or not organization_is_active(session,organization.id): raise HTTPException(404,'Invitation unavailable.')
    invitation = session.query(PlatformInvitation).filter_by(id=invitation_id,organization_id=organization.id).with_for_update().first()
    digest = hashlib.sha256(secret.encode()).hexdigest()
    if (not invitation or not secrets.compare_digest(invitation.token_digest,digest) or invitation.accepted_at or invitation.revoked_at
        or invitation.expires_at <= utc_now() or email.lower() != invitation.email or invitation.issued_by not in operator_subjects()):
        raise HTTPException(404,'Invitation unavailable.')
    if session.query(SystemUser.id).filter_by(organization_id=organization.id,role='admin',is_active=True).filter(SystemUser.auth_user_id.is_not(None)).first():
        raise HTTPException(409,'This organization already has an active linked administrator.')
    if session.query(SystemUser.id).filter((SystemUser.auth_user_id==subject) | ((SystemUser.organization_id==organization.id) & (func.lower(SystemUser.username)==invitation.email))).first():
        raise HTTPException(409,'This account is already linked or unavailable.')
    user=SystemUser(organization_id=organization.id,auth_user_id=subject,username=invitation.email,
                    password_hash='supabase-auth-only',full_name=invitation.full_name,role='admin',is_active=True)
    session.add(user)
    try: session.flush()
    except IntegrityError as exc:
        session.rollback(); raise HTTPException(409,'This account is already linked or unavailable.') from exc
    invitation.accepted_at=utc_now()
    audit(session,subject,organization.id,'platform.admin_accept',{'invitation_id':invitation.id,'user_id':user.id})
    log_action(session,organization_id=organization.id,performed_by_id=user.id,action='settings.user_create',
        target_table='system_user',target_id=user.id,description='First administrator accepted an invitation',after_value=json.dumps(user_data(user)))
    session.commit(); return {'accepted':True}
