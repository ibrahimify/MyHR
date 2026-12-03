"""Authenticated session context for role-aware clients.

Returns the trusted server-side role resolved from the verified JWT and the
SystemUser profile. Clients use it to hide admin-only navigation; it adds
nothing to the auth model and never replaces the backend 403 enforcement.
"""
from fastapi import APIRouter, Depends

from app.context import OrganizationContext, get_organization_context

router = APIRouter(prefix="/api", tags=["session"])


@router.get("/session")
def session(context: OrganizationContext = Depends(get_organization_context)):
    return {"organization_id": context.organization_id, "role": context.role}
