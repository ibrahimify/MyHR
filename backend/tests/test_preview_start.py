from app.preview_start import validate_environment
from fastapi.testclient import TestClient


def test_preview_rejects_unsafe_defaults_and_does_not_echo_secrets(tmp_path):
    assert len(validate_environment({})) == 4
    ca = tmp_path / "ca.crt"
    ca.write_text("synthetic certificate placeholder", encoding="utf-8")
    env = {"MYHR_AUTH_MODE": "supabase", "MYHR_SUPABASE_URL": "https://example.supabase.co",
           "MYHR_CORS_ORIGINS": "https://example.vercel.app",
           "PGSSLROOTCERT": str(ca),
           "MYHR_DATABASE_URL": "postgresql://user:secret@example.com:5432/postgres?sslmode=verify-full"}
    assert validate_environment(env) == []
    for key, value in (("MYHR_AUTH_MODE", "local"), ("MYHR_SUPABASE_URL", "http://example.com"),
                       ("MYHR_CORS_ORIGINS", "https://*.example.com"),
                       ("MYHR_DATABASE_URL", "postgresql://user:secret@example.com/db?sslmode=require"),
                       ("PGSSLROOTCERT", str(tmp_path / "missing.crt"))):
        errors = validate_environment({**env, key: value})
        assert errors and "secret" not in str(errors)


def test_preview_cors_guard_and_middleware_use_same_environment(monkeypatch):
    from app.main import create_app
    origin = "https://preview.example.com"
    monkeypatch.setenv("MYHR_CORS_ORIGINS", origin)
    client = TestClient(create_app())
    headers = {"Origin": origin, "Access-Control-Request-Method": "GET"}
    allowed = client.options("/api/dashboard", headers=headers)
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == origin
    assert allowed.headers["access-control-allow-credentials"] == "true"
    denied = client.options("/api/dashboard", headers={**headers, "Origin": "https://other.example.com"})
    assert denied.status_code == 400
    assert "access-control-allow-origin" not in denied.headers
    assert any("MYHR_CORS_ORIGINS" in error for error in
               validate_environment({"MYHR_CORS_ORIGINS": "https://preview.example.com,*"}))
