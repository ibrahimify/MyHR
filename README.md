# MyHR

[![Web CI](https://github.com/ibrahimify/MyHR/actions/workflows/web-ci.yml/badge.svg?branch=web)](https://github.com/ibrahimify/MyHR/actions/workflows/web-ci.yml)

MyHR is a human resources application developed at the Budapest University of
Technology and Economics. Its PySide6 desktop application and Next.js/FastAPI
web platform share Python business services and SQLAlchemy models.

[Web preview](https://project-lw3ef.vercel.app/welcome) ·
[Windows preview](https://github.com/ibrahimify/MyHR/releases/tag/windows-preview-2026.12.01) ·
[Acceptance matrix](docs/WEB_PARITY_ACCEPTANCE_2026-12-03.md)

Hosted preview data is synthetic and access requires an authorized account.
The recording below uses an owner-authorized copy of desktop work records with
private/contact fields and source credentials omitted. The Windows preview
installer is unsigned.

## Release status

The desktop-faithful visual update on this branch is in progress. Login,
navigation, dashboard charts and the employee table have been revised against
the desktop reference. Full settings, hierarchy, profile/add-edit layout and
hosted data reconciliation still require acceptance. The public deployment and
recording below describe the previously released version, not these unmerged changes.

Implemented workflows include employee records and five profile tabs,
organization hierarchy, titles and progression rules, promotions and increments,
performance reviews, commendations and sanctions, reporting, imports, audit,
settings and user administration. English, Hungarian and Arabic are supported,
including localized CSV/PDF exports and Arabic direction/font handling.
Light and dark theme preferences persist across browser reloads.

The December 4 follow-up adds dashboard distributions and promotion trends,
profile progression milestones, all-period performance charts, an interactive
hierarchy diagram and audited administrator directory CSV export. Current
acceptance covers administrator and HR workflows; operator access and fresh
signup/email confirmation are outside this scope.

[Candidate CI](https://github.com/ibrahimify/MyHR/actions/runs/47404441937)
passed **333 desktop, 226 backend, 100 browser and 8 authentication tests**,
plus build, lint, dependency audit and translation guards. The populated visual
review passed all twelve language/theme/viewport dashboard configurations.
The owner confirmed the read-only desktop interaction checks without errors.
An isolated hosted restart resumed a 2/200-row checkpoint to 200/200, with no
duplicate references or completion audit. A real idle shutdown/cold-start also
passed, and both staging resources were independently verified deleted.
Native automation remains unavailable;
the desktop result is explicitly manual acceptance.

See the [release record](docs/WEB_RELEASE_READINESS_2026-12-04.md),
[visual review](docs/WEB_POPULATED_VISUAL_REVIEW_2026-12-04.md),
[control audit](docs/THESIS_WEB_CONTROL_AUDIT_2026-12-04.md) and
[PR #80](https://github.com/ibrahimify/MyHR/pull/80) for final CI/deployment,
recovery, cleanup and precise evidence limits. Separate Qt and browser
interfaces retain the disclosed presentation differences.

## 30-second demonstration

![Populated MyHR web demonstration](docs/media/web/myhr-web-demo.gif)

[Watch/download MP4](docs/media/web/myhr-web-demo.mp4) |
[Capture provenance](docs/media/web/myhr-web-demo.provenance.json)

Continuous Chromium interaction against disposable local production-mode
services, uniformly retimed to exactly 30 seconds. It shows populated dashboard,
profile/performance, hierarchy and reporting workflows in light and dark themes.
This recording is demonstration evidence; hosted recovery and desktop interaction
are verified separately. No scientific experiment or personnel decision is shown.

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
