from app.preview_start import validate_environment


def test_preview_rejects_unsafe_defaults_and_does_not_echo_secrets():
    assert len(validate_environment({})) == 4
    env = {"MYHR_AUTH_MODE": "supabase", "MYHR_SUPABASE_URL": "https://example.supabase.co",
           "MYHR_CORS_ORIGINS": "https://example.vercel.app",
           "MYHR_DATABASE_URL": "postgresql://user:secret@example.com:5432/postgres?sslmode=require"}
    assert validate_environment(env) == []
    for key, value in (("MYHR_AUTH_MODE", "local"), ("MYHR_SUPABASE_URL", "http://example.com"),
                       ("MYHR_CORS_ORIGINS", "https://*.example.com"),
                       ("MYHR_DATABASE_URL", "postgresql://user:secret@example.com/db?sslmode=disable")):
        errors = validate_environment({**env, key: value})
        assert errors and "secret" not in str(errors)
