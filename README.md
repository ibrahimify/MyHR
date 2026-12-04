# MyHR

[![Web CI](https://github.com/ibrahimify/MyHR/actions/workflows/web-ci.yml/badge.svg?branch=web)](https://github.com/ibrahimify/MyHR/actions/workflows/web-ci.yml)

MyHR is a human resources application developed at the Budapest University of
Technology and Economics. Its PySide6 desktop application and Next.js/FastAPI
web platform share Python business services and SQLAlchemy models.

[Web preview](https://project-lw3ef.vercel.app/welcome) ·
[Windows preview](https://github.com/ibrahimify/MyHR/releases/tag/windows-preview-2026.12.01) ·
[Acceptance matrix](docs/WEB_PARITY_ACCEPTANCE_2026-12-03.md)

The public demonstration uses synthetic employees. Hosted access requires an
authorized account. The Windows preview installer is unsigned.

## Release status

Implemented workflows include employee records and five profile tabs,
organization hierarchy, titles and progression rules, promotions and increments,
performance reviews, commendations and sanctions, reporting, imports, audit,
settings and user administration. English, Hungarian and Arabic are supported,
including localized CSV/PDF exports and Arabic direction/font handling.
Light and dark theme preferences persist across browser reloads.

Application checkpoint `958f17bf5bd287b91ce6646530b526e59a315fc1` matched both
public services. Its [merged CI](https://github.com/ibrahimify/MyHR/actions/runs/47076223824)
passed **333 desktop, 216 backend, 79 browser and 6 authentication checks**,
plus build, lint, dependency audit and translation-catalog checks. The acceptance
matrix identifies each live test's exact revision and environment.

Four acceptance gates remain open: native desktop interaction, isolated hosted
worker termination/idle-sleep recovery, configured operator access, and fresh
hosted signup/email confirmation. Local recovery and hosted browser reconnect
pass but do not establish hosted process recovery. The preview supports a
supervised demonstration of verified workflows; full parity and `web-v1.0`
remain pending. See the [current handoff](docs/WEB_RELEASE_READINESS_2026-12-04.md).

## Architecture and layout

Desktop widgets and web components are separate interfaces. Shared services
implement business rules. Desktop data uses local SQLite; hosted data uses
PostgreSQL and Supabase Auth. FastAPI resolves organization and permissions;
hiding a control is not an authorization boundary.

| Directory | Purpose |
| --- | --- |
| `src/ui/` | PySide6 desktop interface |
| `src/database/`, `src/services/` | Shared models and business services |
| `backend/` | FastAPI, Alembic migrations and API tests |
| `frontend/` | Next.js, TypeScript and Playwright tests |
| `tests/`, `docs/` | Shared regression tests and engineering evidence |

## Local development

Use Python 3.12 and Node.js 20, matching CI. Start at the repository root.
Keep private environment files and databases untracked. Never run web migrations
against desktop `myhr.db`.

### Desktop

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Offline demonstration accounts are `admin` / `admin123` and
`hr_officer` / `hr123`. They do not authenticate to the hosted platform.

### Backend

Use the activated Python environment in a separate terminal:

```powershell
python -m pip install -r backend/requirements.txt
New-Item -ItemType Directory -Force .scratch | Out-Null
Set-Location backend
$env:MYHR_DATABASE_URL = "sqlite:///../.scratch/web-local.db"
$env:MYHR_AUTH_MODE = "local"
alembic upgrade head
python -m scripts.seed_local_demo --database-url sqlite:///../.scratch/web-local.db
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The seed command creates synthetic records in a disposable SQLite database.
Health endpoint: `http://127.0.0.1:8000/health`.

### Frontend

In another terminal, starting from the repository root:

```powershell
Set-Location frontend
npm ci
$env:NEXT_PUBLIC_API_URL = "http://127.0.0.1:8000"
$env:NEXT_PUBLIC_AUTH_MODE = "local"
npm run dev
```

Open `http://localhost:3000`. Never enable local authentication on public hosting.
For hosted settings, use [backend/.env.example](backend/.env.example) and
[frontend/.env.example](frontend/.env.example). Hosted operation requires an Auth
user linked to an active MyHR profile. Only the publishable key belongs in the
browser. See [deployment guidance](docs/WEB_PREVIEW_DEPLOYMENT.md).

## Verification

The [CI workflow](.github/workflows/web-ci.yml) defines required checks.
In an activated Python environment:

```powershell
# Repository root
python -m pip install -r requirements.txt -r requirements-research.txt -r backend/requirements.txt
python -m pytest tests -q
python scripts/export_web_desktop_messages.py --check

Set-Location backend
python -m pytest -q

Set-Location ../frontend
npm ci
npm audit --omit=dev
node --test scripts/verify-preview.test.mjs
npm run lint
npm run build
npm run test:e2e
npx playwright test --config playwright.welcome-auth.config.ts
```

Install Chromium with `npx playwright install chromium` before the first browser
run. Browser tests start their own frontend/API and disposable database. On
headless Linux, set `QT_QPA_PLATFORM=offscreen` for Qt tests. Installing research
dependencies for shared tests does not authorize research experiments.
Local checks alone are not hosted acceptance.

## Security and research boundaries

- FastAPI verifies identity and resolves organization and role from a server-owned
  profile. Tenant-scoped queries and PostgreSQL RLS protect organization data.
- HR work details and administrator-only private fields/actions have API permissions.
  Platform operators use a separate access gate.
- Employee reference counters are monotonic. Test cleanup preserves existing
  employees and counters.
- Anomaly results support human review and never trigger personnel decisions.
  The research holdout and protocol remain outside release engineering.

Read [SECURITY.md](SECURITY.md), [CONTRIBUTING.md](CONTRIBUTING.md) and
[Licensing and IP](docs/LICENSING_AND_IP.md). No open-source license is selected.

## Branches and evidence

| Branch | Purpose |
| --- | --- |
| `master` | Preserved Project Laboratory submission |
| `thesis` | Standalone desktop baseline |
| `research` | Research implementation and submitted evidence |
| `web` | Hosted platform and parity work |

The immutable `tdk-2026-submission` tag preserves submitted research evidence.
The acceptance matrix records workflow status, test provenance and cleanup.
Private screenshots and export proofs are excluded from Git; their release
checkout index is `.scratch/parity-2026-12-03/INDEX.md`.
