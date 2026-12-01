"""Tenant administration; web identities are managed by Supabase Auth."""
import hashlib
import json
import secrets
from datetime import timedelta
from uuid import uuid4, UUID

from sqlalchemy import func, text
from sqlalchemy.exc import IntegrityError

from fastapi import HTTPException

from app.config import get_settings
from app.organization_access import organization_is_active
from src.database.connection import log_action
from src.core.time import utc_now
from src.database.models import Organization, OrganizationSettings, OrganizationInvitation, SystemUser


def locked_admin(session, context):
    if context.role != "admin":
        raise HTTPException(403, "Only administrators can change organization settings or users.")
    if session.get_bind().dialect.name == "sqlite" and not session.in_transaction():
        session.connection().exec_driver_sql("BEGIN IMMEDIATE")
    organization = session.query(Organization).filter_by(id=context.organization_id).with_for_update().first()
    if organization is None: raise HTTPException(404, "Organization not found.")
    if not organization_is_active(session, context.organization_id): raise HTTPException(403, "This organization is suspended.")
    query = session.query(SystemUser).filter_by(organization_id=context.organization_id, role="admin", is_active=True)
    actor = query.filter_by(id=context.user_id).first() if context.user_id else query.order_by(SystemUser.id).first()
    if actor is None or (get_settings().auth_mode == "supabase" and
                         (not context.auth_user_id or actor.auth_user_id != context.auth_user_id)):
        raise HTTPException(403, "An active administrator is required.")
    return organization, actor


def settings_data(session, tenant):
    organization = session.query(Organization).filter_by(id=tenant).first()
    if organization is None: raise HTTPException(404, "Organization not found.")
    row = session.query(OrganizationSettings).filter_by(organization_id=tenant).first()
    return dict(name=organization.name, subtitle=row.subtitle if row else "Employee Management",
        address=row.address if row else "", fiscal_start=row.fiscal_start if row else "01-01",
        timezone=row.timezone if row else "Europe/Budapest", revision=row.revision if row else 0)


def save_settings(session, context, values):
    organization, actor = locked_admin(session, context)
    before = settings_data(session, context.organization_id)
    if before["revision"] != values["revision"]:
        raise HTTPException(409, "Organization settings changed. Reload before saving.")
    row = session.query(OrganizationSettings).filter_by(organization_id=context.organization_id).first()
    if row is None:
        row = OrganizationSettings(organization_id=context.organization_id); session.add(row)
    organization.name = values["name"]
    for key in ("subtitle", "address", "fiscal_start", "timezone"): setattr(row, key, values[key])
    row.revision = before["revision"] + 1
    after = dict(values, revision=row.revision)
    log_action(session, organization_id=context.organization_id, performed_by_id=actor.id,
        action="settings.general", target_table="organization", target_id=organization.id,
        description="Organization settings updated", before_value=json.dumps(before), after_value=json.dumps(after))
    session.commit()
    return after


def user_data(row):
    result = dict(id=row.id, username=row.username, full_name=row.full_name, role=row.role,
                  is_active=bool(row.is_active), linked=bool(row.auth_user_id),
                  created_at=row.created_at.isoformat() if row.created_at else None,
                  last_login=row.last_login.isoformat() if row.last_login else None)
    # A revision prevents accidental lost updates without exposing Auth IDs/hashes.
    result["revision"] = hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()
    return result


def save_user(session, context, user_id, values):
    _, actor = locked_admin(session, context)
    row = session.query(SystemUser).filter_by(organization_id=context.organization_id, id=user_id).with_for_update().first()
    if row is None or row.role not in ("admin", "hr_officer"):
        raise HTTPException(404, "User not found.")
    before = user_data(row)
    if before["revision"] != values["revision"]: raise HTTPException(409, "User changed. Reload before saving.")
    if row.role == "admin" and row.is_active and (values["role"] != "admin" or not values["is_active"]):
        admins = session.query(SystemUser).filter_by(organization_id=context.organization_id, role="admin", is_active=True)
        if get_settings().auth_mode == "supabase": admins = admins.filter(SystemUser.auth_user_id.is_not(None))
        if admins.count() <= 1: raise HTTPException(409, "The last active administrator must remain active.")
    if values["is_active"] and get_settings().auth_mode == "supabase" and not row.auth_user_id:
        raise HTTPException(409, "Link a verified Auth account before activating this user.")
    for key in ("full_name", "role", "is_active"): setattr(row, key, values[key])
    after = user_data(row)
    action = "settings.user_update"
    if before["is_active"] != after["is_active"]: action = "settings.user_reactivate" if after["is_active"] else "settings.user_deactivate"
    log_action(session, organization_id=context.organization_id, performed_by_id=actor.id,
        action=action, target_table="system_user", target_id=row.id,
        description="Organization user updated", before_value=json.dumps(before), after_value=json.dumps(after))
    session.commit()
    return after


def create_invitation(session, context, values):
    _, actor = locked_admin(session, context)
    email = values["email"].lower()
    if session.query(SystemUser.id).filter(SystemUser.organization_id==context.organization_id, func.lower(SystemUser.username)==email).first():
        raise HTTPException(409, "This organization already has a profile with that email.")
    secret = secrets.token_urlsafe(32)
    invitation = OrganizationInvitation(id=str(uuid4()), organization_id=context.organization_id,
        token_digest=hashlib.sha256(secret.encode()).hexdigest(), email=email,
        full_name=values["full_name"], role=values["role"], created_by_id=actor.id,
        expires_at=utc_now()+timedelta(days=2))
    session.add(invitation)
    log_action(session, organization_id=context.organization_id, performed_by_id=actor.id,
        action="settings.user_invite", target_table="organization_invitation",
        description="Invitation created", after_value=json.dumps({"invitation_id":invitation.id,"email":email,"role":invitation.role}))
    session.commit()
    return {"id":invitation.id, "token":secret, "expires_at":invitation.expires_at.isoformat()}


def verified_email(session, subject):
    # Never authorize against user-editable JWT metadata; read verified Auth record.
    if session.get_bind().dialect.name != "postgresql": return None
    return session.execute(text("SELECT email FROM auth.users WHERE id=CAST(:id AS uuid) AND email_confirmed_at IS NOT NULL AND deleted_at IS NULL AND (banned_until IS NULL OR banned_until < now())"), {"id":subject}).scalar_one_or_none()


def accept_invitation(session, claims, invitation_id, secret):
    """Redeem once only for a verified Auth identity with the invited email."""
    if not claims or not claims.get("sub"):
        raise HTTPException(401, "Sign in to a verified account to accept an invitation.")
    try: subject = str(UUID(str(claims["sub"])))
    except (ValueError, TypeError) as exc: raise HTTPException(401, "Invalid account.") from exc
    email = verified_email(session, subject)
    candidate = session.query(OrganizationInvitation.organization_id).filter_by(id=invitation_id).first()
    if email is None or candidate is None: raise HTTPException(404, "Invitation unavailable.")
    session.query(Organization).filter_by(id=candidate.organization_id).with_for_update().one()
    if not organization_is_active(session, candidate.organization_id): raise HTTPException(404, "Invitation unavailable.")
    invitation = session.query(OrganizationInvitation).filter_by(id=invitation_id,organization_id=candidate.organization_id).with_for_update().first()
    digest = hashlib.sha256(secret.encode()).hexdigest()
    if (invitation is None or not secrets.compare_digest(invitation.token_digest,digest) or
        invitation.accepted_at is not None or invitation.revoked_at is not None or
        invitation.expires_at <= utc_now() or not email or email.lower() != invitation.email):
        raise HTTPException(404, "Invitation unavailable.")
    creator_query = session.query(SystemUser.id).filter_by(id=invitation.created_by_id,organization_id=invitation.organization_id,role="admin",is_active=True)
    if get_settings().auth_mode == "supabase": creator_query = creator_query.filter(SystemUser.auth_user_id.is_not(None))
    creator = creator_query.first()
    if not creator: raise HTTPException(409, "Invitation is no longer valid. Contact an administrator.")
    if session.query(SystemUser.id).filter((SystemUser.auth_user_id==subject) | ((SystemUser.organization_id==invitation.organization_id) & (func.lower(SystemUser.username)==invitation.email))).first():
        raise HTTPException(409, "This account is already linked or unavailable.")
    user = SystemUser(organization_id=invitation.organization_id,auth_user_id=subject,username=invitation.email,
        password_hash="supabase-auth-only",full_name=invitation.full_name,role=invitation.role,is_active=True)
    session.add(user)
    try: session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(409, "This account is already linked or unavailable.") from exc
    invitation.accepted_at=utc_now()
    log_action(session, organization_id=invitation.organization_id, performed_by_id=user.id,
        action="settings.user_create", target_table="system_user", target_id=user.id,
        description="User accepted an organization invitation", after_value=json.dumps(user_data(user)))
    session.commit()
    return {"accepted":True}
