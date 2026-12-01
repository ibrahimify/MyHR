# Public preview deployment preparation

This is a proposed Render API and Vercel frontend setup, not evidence of a live
deployment. The free Render service sleeps when idle and may restart at any time.
Queued jobs can pause until the service receives traffic and starts again. It is
not a production background-worker guarantee; verify interruption and recovery
before use. Render states that its free instances are not for production.

## Render API

Connect the repository, choose the reviewed preview feature branch for initial
verification, a Python Web Service and free compute. After that branch merges,
switch deployment to `web`. Use repository root as the root directory. Build command:

```
python -m pip install -r backend/requirements.txt
```

Start command:

```
cd backend && python -m app.preview_start
```

Set `PYTHON_VERSION` to a supported Python 3.12 release. Add these values only
in Render's private environment settings, never to the repository or chat:

- `MYHR_AUTH_MODE`: `supabase`.
- `MYHR_SUPABASE_URL`: the existing project's HTTPS origin.
- `MYHR_DATABASE_URL`: the authorized hosted PostgreSQL session connection URL,
  with URL-encoded credentials and `sslmode=verify-full`.
  The backend uses a privileged database connection for identity mapping and
  job discovery; protect this secret and restrict who can view service settings.
- `PGSSLROOTCERT`: the path to the project's Supabase CA certificate. Obtain the
  certificate from Supabase Database Settings and provide it as a Render secret
  file, for example `/etc/secrets/supabase-ca.crt`. Do not upload a private key.
- `MYHR_CORS_ORIGINS`: the exact HTTPS Vercel origin, without a path. Multiple
  explicitly trusted origins can be comma-separated; do not use a wildcard.

The preview entry point refuses to start with local authentication, an absent
database, a non-TLS connection, or invalid origins. It permits `require` for
compatibility, but that mode does not authenticate the server; verify-full with
the correct CA is the release target. It does not verify database availability,
schema version, or service capacity. Do not enable a platform-operator
allowlist until an appropriate operator and deployment are deliberately set up.
No migrations run automatically on startup; before launch, confirm the intended
database is already at the required Alembic revision using an authorized operator.

## Vercel frontend

Import the same GitHub repository and select the reviewed preview feature branch
for initial verification, with `frontend` as the root directory. Switch to `web`
after merge. Set the build command to `node scripts/verify-preview.mjs && npm run
build`, which rejects missing/insecure URLs, local auth and known secret key
formats before building. Set the build-time variables `NEXT_PUBLIC_API_URL` to the Render HTTPS
origin, `NEXT_PUBLIC_AUTH_MODE` to `supabase`, `NEXT_PUBLIC_SUPABASE_URL` to the
project HTTPS origin, and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` to its public
publishable (or legacy anon) key. Never put a secret/service-role key in a
`NEXT_PUBLIC_` variable. Configure the exact Vercel origin in Render CORS and in
the Supabase Auth redirect allowlist. Redeploy after changing build-time values.
The build check is a safeguard, not proof that the key belongs to the intended
project or that the deployed service and Auth configuration are correct. Verify
the public key and URL come from the same intended Supabase project.

## Verification gates

Check public health and unauthenticated denial; sign in using the authorized
test identity; verify role boundaries, employee and report workflows, imports
and polling. Exercise a bounded synthetic import across a service restart and
idle sleep; check recovery and cleanup only run-owned records and audit entries.
Verify invitation redirect and email only when appropriately configured and
authorized. Inspect exact final commit CI and review, report cold starts,
recovery behavior, account access, cleanup and any unverified production limits.
Never call a public preview production-ready solely because health returns 200.

References: [Render FastAPI deployment](https://render.com/docs/deploy-fastapi),
[Render free-instance limits](https://render.com/docs/free),
[Supabase Postgres connections](https://supabase.com/docs/guides/database/connecting-to-postgres).
