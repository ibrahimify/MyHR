# Public preview deployment preparation

## Release-branch Preview configuration — December 2, 2026

Vercel CLI authentication restored deployment-log access. PR71's failing preview
on `ef99918988fca6a0f4a99e9f62be3c3efe725097` failed the existing configuration
guard because its four required public variables were scoped only to Production.
The verified Production API origin, Auth mode, Supabase origin and publishable
key were copied to Preview for `feature/public-release-completion` only. Their
values were not printed or committed; the temporary environment export was
removed. Production settings, authentication protection and the build guard
were unchanged.

Redeployment `dpl_CGFaeHqr7cV54rK3LTHZvvhSjWEn` built that same commit and reached
Ready. PR71's Vercel check changed to success; all its existing Web CI and security
checks passed. The stable branch alias is
https://myhr-git-feature-public-release-completion-team-ibrahim.vercel.app.

This verifies the frontend build, not end-to-end release readiness. Requests to
both the immutable preview and branch alias returned 302 to `vercel.com` under
Vercel protection. The shared Render API rejected preflights from both preview
origins with 400 and no allowed-origin header. That API still follows `web`,
not the release branch's new employee endpoints. No protection or CORS boundary
was relaxed, and no production alias or Render branch was changed. A complete
preview needs an appropriately configured backend and authorized browser access;
final deployment verification remains a release gate. PR71 remains draft.

The public preview uses Render for the API and Vercel for the frontend, both
tracking `web`. The free Render service sleeps when idle and may restart at any time.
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
database, a connection without `verify-full` and a readable CA file, or invalid
origins. It does not verify database availability,
certificate validity, schema version, or service capacity. The database driver
checks the certificate during connection. Do not enable a platform-operator
allowlist until an appropriate operator and deployment are deliberately set up.
No migrations run automatically on startup; before launch, confirm the intended
database is already at the required Alembic revision using an authorized operator.

## Vercel branch routing

Production tracks `web`, with `frontend` as the project root. The static website
tracks `feat/landing-page` through GitHub Pages. `frontend/vercel.json` disables
Vercel Git deployments for that branch. Other web preview branches still require
appropriately scoped public configuration and existing access protection.

On December 5, the latest failed builds were landing-branch Preview deployments,
not Production failures. Their logs stopped at `verify-preview.mjs` because the
required public variables were absent. Production revision `9d55b2a` was Ready.
Do not weaken the guard or copy hosted credentials into the static website.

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

## Synthetic demonstration data

The hosted organization named `MyHR Demo Organization` contains 60 synthetic
employees (`DEMO-WEB-01` through `DEMO-WEB-60`) and the `SYNTHETIC-DEMO` title.
They were created through the authenticated API and durable import workflow;
repeating the seeder detected the existing records without creating duplicates.
No desktop employee data was imported. These records are intended to remain in
the demonstration organization and are visibly marked as synthetic.
On 2026-12-01, authenticated live requests for dashboard, report options,
import policy and synthetic scenarios returned 200; the tenant administrator
was denied access to the platform operator endpoint with 403. Desktop login and
desktop/mobile dashboard screenshots were captured from the live deployment.
A synthetic-only anomaly-review job completed on the public backend; its result
was purged and the run-owned job was removed and verified absent. Its output is
for human review and does not trigger personnel decisions.

For another explicitly designated demo organization, an administrator can run
`python scripts/seed_web_demo.py` with `MYHR_DEMO_API_URL`, `MYHR_DEMO_TOKEN`,
and `MYHR_DEMO_ORGANIZATION` set privately in the process environment. The API
URL must be an HTTPS origin. The organization name must match exactly and include
`demo`. The script checks reserved identifiers and the demo title, previews the
import, uses a fixed idempotency key and verifies the resulting directory entries.
It recognizes the original three-record demo and refuses other partial or
conflicting demo data for manual inspection. Never save a
token to the repository, a command history or a screenshot.

The restart test observed an invalid-row job running before a service restart and
completing afterward, but did not prove the job was interrupted. Restart recovery
is inconclusive, and idle-sleep recovery and invitation email delivery have not
been verified in the public deployment. The owner clarified that the password
shown in the earlier screenshot was a fake value.

References: [Render FastAPI deployment](https://render.com/docs/deploy-fastapi),
[Render free-instance limits](https://render.com/docs/free),
[Supabase Postgres connections](https://supabase.com/docs/guides/database/connecting-to-postgres).
