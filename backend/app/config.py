"""Backend configuration loaded from the environment."""

import os

from pydantic import field_validator, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app._paths import REPO_ROOT

_DEFAULT_SQLITE_PATH = os.path.join(REPO_ROOT, ".scratch", "web-local.db")
_DEFAULT_DATABASE_URL = f"sqlite:///{_DEFAULT_SQLITE_PATH}"


class Settings(BaseSettings):
    """Application settings.

    The database engine is config-switchable through ``MYHR_DATABASE_URL``.
    When unset it defaults to an isolated disposable SQLite database under
    ``.scratch``. Set a ``postgresql+psycopg://`` URL to point at Postgres.
    """

    model_config = SettingsConfigDict(env_prefix="MYHR_", env_file=".env", extra="ignore")

    app_name: str = "MyHR API"
    database_url: str = _DEFAULT_DATABASE_URL
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    auth_mode: str = "supabase"
    supabase_url: str = ""
    platform_admin_subjects: str = ""
    import_dispatcher_enabled: bool = True
    import_dispatch_interval_seconds: int = Field(default=5, ge=1, le=60)
    import_upload_retention_days: int = Field(default=7, ge=1, le=365)
    import_result_retention_days: int = Field(default=30, ge=1, le=3650)

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @field_validator("database_url")
    @classmethod
    def select_psycopg_driver(cls, value: str) -> str:
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @field_validator("auth_mode")
    @classmethod
    def validate_auth_mode(cls, value: str) -> str:
        if value not in {"local", "supabase"}:
            raise ValueError("auth_mode must be 'local' or 'supabase'")
        return value


def get_settings() -> Settings:
    return Settings()
