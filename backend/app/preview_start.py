"""Fail closed before starting a publicly reachable preview API."""
import os
from urllib.parse import parse_qs, urlsplit


def _https_origin(value: str) -> bool:
    try:
        parts = urlsplit(value)
        return (parts.scheme == "https" and bool(parts.hostname) and "*" not in parts.hostname
                and (parts.port is None or 1 <= parts.port <= 65535) and not parts.username
                and not parts.password and not parts.path and not parts.query and not parts.fragment
                and parts.hostname not in ("localhost", "127.0.0.1", "::1"))
    except ValueError:
        return False


def validate_environment(env):
    """Return field names only, never environment values or credentials."""
    errors = []
    if env.get("MYHR_AUTH_MODE") != "supabase":
        errors.append("MYHR_AUTH_MODE must be supabase")
    if not _https_origin(env.get("MYHR_SUPABASE_URL", "")):
        errors.append("MYHR_SUPABASE_URL must be an HTTPS origin")
    origins = env.get("MYHR_CORS_ORIGINS", "").split(",")
    if not origins or any(not _https_origin(origin.strip()) for origin in origins):
        errors.append("MYHR_CORS_ORIGINS must contain HTTPS origins")
    try:
        database = urlsplit(env.get("MYHR_DATABASE_URL", ""))
        params = parse_qs(database.query, keep_blank_values=True)
        sslmode = params.get("sslmode", [])
        root_values = params.get("sslrootcert", [env.get("PGSSLROOTCERT", "")])
        root_certificate = root_values[0] if len(root_values) == 1 else ""
        valid_database = (database.scheme in ("postgresql", "postgresql+psycopg")
                          and bool(database.hostname) and bool(database.username)
                          and bool(database.password) and database.path not in ("", "/")
                          and sslmode == ["verify-full"] and bool(root_certificate)
                          and os.path.isfile(root_certificate) and os.access(root_certificate, os.R_OK))
    except (ValueError, OSError):
        valid_database = False
    if not valid_database:
        errors.append("MYHR_DATABASE_URL must use verify-full with a readable CA certificate")
    return errors


def main():
    errors = validate_environment(os.environ)
    if errors:
        raise SystemExit("Preview configuration invalid: " + "; ".join(errors))
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.environ.get("PORT", "10000")))


if __name__ == "__main__":
    main()
