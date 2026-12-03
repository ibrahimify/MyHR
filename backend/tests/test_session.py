"""Session endpoint: returns the caller's server-resolved organization and role."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.context import (
    get_authorized_session,
    get_organization_context,
    verify_access_token,
)
from app.db import get_identity_session
from app.main import create_app
from src.database.models import Base, Organization, SystemUser


@pytest.fixture()
def session_api(monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setenv("MYHR_AUTH_MODE", "supabase")
    monkeypatch.setenv("MYHR_SUPABASE_URL", "https://example.supabase.co")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    with session_factory() as session:
        session.add_all(
            [
                Organization(id=1, name="First", slug="first"),
                SystemUser(
                    id=1,
                    organization_id=1,
                    auth_user_id="11111111-1111-1111-1111-111111111111",
                    username="admin@example.test",
                    password_hash="supabase-auth",
                    role="admin",
                    full_name="First Admin",
                    is_active=True,
                ),
                SystemUser(
                    id=2,
                    organization_id=1,
                    auth_user_id="22222222-2222-2222-2222-222222222222",
                    username="officer@example.test",
                    password_hash="supabase-auth",
                    role="hr_officer",
                    full_name="First Officer",
                    is_active=True,
                ),
            ]
        )
        session.commit()

    app = create_app()

    def session_override():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_identity_session] = session_override
    app.dependency_overrides[get_authorized_session] = session_override
    with TestClient(app) as client:
        yield client
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_session_requires_authentication(session_api):
    response = session_api.get("/api/session")

    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication is required."}


def test_session_returns_admin_role(session_api):
    session_api.app.dependency_overrides[verify_access_token] = lambda: {
        "sub": "11111111-1111-1111-1111-111111111111"
    }

    response = session_api.get("/api/session")

    assert response.status_code == 200
    assert response.json() == {"organization_id": 1, "role": "admin"}
    assert response.headers["cache-control"] == "private, no-store"
    assert response.headers["vary"] == "Authorization"


def test_session_returns_hr_officer_role(session_api):
    session_api.app.dependency_overrides[verify_access_token] = lambda: {
        "sub": "22222222-2222-2222-2222-222222222222"
    }

    response = session_api.get("/api/session")

    assert response.status_code == 200
    assert response.json() == {"organization_id": 1, "role": "hr_officer"}
