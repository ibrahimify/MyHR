"""Tenant administration; web identities are managed by Supabase Auth."""
import hashlib
import json

from fastapi import HTTPException

from app.config import get_settings
from src.database.connection import log_action
from src.database.models import Organization, OrganizationSettings, SystemUser


def locked_admin(session, context):
    if context.role != "admin":
        raise HTTPException(403, "Only administrators can change organization settings or users.")
    if session.get_bind().dialect.name == "sqlite" and not session.in_transaction():
        session.connection().exec_driver_sql("BEGIN IMMEDIATE")
    organization = session.query(Organization).filter_by(id=context.organization_id).with_for_update().first()
    if organization is None: raise HTTPException(404, "Organization not found.")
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
