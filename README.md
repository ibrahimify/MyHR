# MyHR

[![Web CI](https://github.com/ibrahimify/MyHR/actions/workflows/web-ci.yml/badge.svg?branch=web)](https://github.com/ibrahimify/MyHR/actions/workflows/web-ci.yml)

MyHR is a human resources management application developed at the Budapest
University of Technology and Economics. It ships as two interfaces over one set
of business rules: a PySide6 desktop application and a Next.js/FastAPI web
platform that share the same Python services and SQLAlchemy models.

[Web preview](https://project-lw3ef.vercel.app/welcome) ·
[Windows preview](https://github.com/ibrahimify/MyHR/releases/tag/windows-preview-2026.12.01) ·
[Acceptance matrix](docs/WEB_PARITY_ACCEPTANCE_2026-12-03.md)

Hosted data is synthetic and signing in requires an authorized account. The
Windows build is an unsigned preview.

## Walkthrough

<p align="center">
  <img src="docs/media/web/myhr-web-demo.gif" alt="MyHR web walkthrough" width="900"/>
</p>

The [30-second MP4 walkthrough](docs/media/web/myhr-web-demo.mp4) is a continuous
Chromium recording of the web platform, uniformly retimed to exactly 30 seconds
(capture details and checksums in
[`myhr-web-demo.provenance.json`](docs/media/web/myhr-web-demo.provenance.json)).
It opens from the public landing page, enters the workforce dashboard with its
distribution and promotion-trend charts, inspects a populated employee profile
with the promotion race and performance reviews, switches to dark mode, changes
the interface language to Hungarian and Arabic (right-to-left), and reviews the
organization hierarchy and yearly report. The walkthrough uses a fictional
300-employee company copied read-only from the desktop demonstration data, with
private and contact fields omitted. No real person or personnel decision is shown.

## Features

The web and desktop interfaces cover the same workforce workflows:

- **Dashboard** with headcount, promotion pipeline, commendation and sanction
  KPIs, an employees-by-organization-level distribution and a promotion trend.
- **Employees** directory and full profile with five tabs (personal details,
  performance reviews, promotion history, commendations, sanctions) and a live
  promotion race.
- **Organization hierarchy** across division, department, unit and team, with a
  diagram and reporting-line inspector.
- **Promotions and increments** with the configurable promotion race, decision
  evidence and approvals.
- **Commendations and sanctions** with the three-per-role commendation cap and
  1–12 month sanction delays.
- **Reporting, imports, audit log and settings** including yearly PDF/CSV
  reports, bulk CSV/XLSX import with validation, an immutable audit trail and
  per-organization configuration.
- **English, Hungarian and Arabic** interfaces with right-to-left layout, plus
  light and dark themes.

Administrator and HR workflows are covered; platform-operator access and
self-service account registration are out of scope for this release.

## Status

The latest `web` revision is deployed and the desktop-faithful visual update is
live: login, navigation, dashboard charts, the full-width employee table and
profile, and the audit, import and settings pages have been revised against the
desktop reference. Continuous integration on `web` runs desktop, backend, browser
and authentication suites plus build, lint, dependency audit and translation
guards. The desktop and browser interfaces are feature-faithful rather than
pixel-identical; the disclosed presentation differences are described below.

See the [release record](docs/WEB_RELEASE_READINESS_2026-12-04.md),
[visual review](docs/WEB_POPULATED_VISUAL_REVIEW_2026-12-04.md) and
[control audit](docs/THESIS_WEB_CONTROL_AUDIT_2026-12-04.md) for precise
evidence and limits.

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

Optional `NEXT_PUBLIC_DEMO_ADMIN_EMAIL` and `NEXT_PUBLIC_DEMO_HR_EMAIL` settings
allow the login names `admin` and `hr_officer` for separately provisioned hosted
demonstration accounts. Supabase still verifies each account's password. These
aliases do not create accounts or enable the offline desktop passwords.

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
