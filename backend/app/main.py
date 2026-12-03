"""FastAPI application entry point.

The app imports the existing desktop packages and exposes web routes through
shared service modules instead of duplicating business logic.
"""

# Import side effect: puts the repository root on sys.path so `src` resolves.
import app._paths  # noqa: F401
import os
import re

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.import_dispatcher import lifespan
from app.routers.employees import router as employee_router
from app.routers.org_units import router as org_unit_router
from app.routers.titles import router as title_router
from app.routers.recognition import router as recognition_router
from app.routers.progression import router as progression_router
from app.routers.reporting import router as reporting_router
from app.routers.audit import router as audit_router
from app.routers.imports import router as import_router
from app.routers.tenant_admin import router as tenant_admin_router
from app.routers.synthetic_reviews import router as synthetic_review_router
from app.routers.platform_admin import router as platform_admin_router
from app.routers.session import router as session_router

# Reuse the existing desktop packages. Imported here to confirm the backend
# can reference them; the model and policy modules are not re-declared.
from src.database import models as _models  # noqa: F401
from src.services import promotion_policy as _promotion_policy  # noqa: F401


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        lifespan=lifespan,
        version="0.1.0",
        description="MyHR web API. Business endpoints use the /api prefix.",
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    application.include_router(employee_router)
    application.include_router(org_unit_router)
    application.include_router(title_router)
    application.include_router(recognition_router)
    application.include_router(progression_router)
    application.include_router(reporting_router)
    application.include_router(audit_router)
    application.include_router(import_router)
    application.include_router(tenant_admin_router)
    application.include_router(synthetic_review_router)
    application.include_router(platform_admin_router)
    application.include_router(session_router)

    @application.get("/health", tags=["system"])
    def health() -> dict:
        result = {"status": "ok"}
        revision = os.environ.get("RENDER_GIT_COMMIT", "")
        if re.fullmatch(r"[0-9a-f]{40}", revision):
            result["revision"] = revision
        return result

    return application


app = create_app()
