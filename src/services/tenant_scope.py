"""Scope reused ORM read helpers without changing desktop session defaults.

The web still uses database RLS. This additional query boundary also protects
SQLite tests and shared helpers that predate multi-tenancy. It does not scope
raw SQL or replace explicit tenant validation on writes.
"""
from contextlib import contextmanager

from sqlalchemy import event
from sqlalchemy.orm import with_loader_criteria

from src.database.models import Base


@contextmanager
def tenant_scope(session, organization_id):
    previous = session.info.get("shared_service_tenant")
    if previous is not None and previous != organization_id:
        raise ValueError("Cannot switch tenants inside a shared service operation.")
    if previous is not None:
        yield session
        return
    # Do not allow previously loaded relationships to evade query criteria.
    if session.new or session.dirty or session.deleted:
        raise ValueError("Shared tenant operations require a clean session.")
    session.expire_all()
    models = [m.class_ for m in Base.registry.mappers if hasattr(m.class_, "organization_id")]

    def scope(execution):
        if execution.is_select:
            execution.statement = execution.statement.options(*[
                with_loader_criteria(model, model.organization_id == organization_id, include_aliases=True)
                for model in models
            ])

    session.info["shared_service_tenant"] = organization_id
    event.listen(session, "do_orm_execute", scope)
    try:
        yield session
    finally:
        event.remove(session, "do_orm_execute", scope)
        session.info.pop("shared_service_tenant", None)
