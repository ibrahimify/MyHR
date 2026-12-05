# MyHR - Web Application

[![Web CI](https://github.com/ibrahimify/MyHR/actions/workflows/web-ci.yml/badge.svg?branch=web)](https://github.com/ibrahimify/MyHR/actions/workflows/web-ci.yml)

MyHR is a human resources management application developed at Budapest University
of Technology and Economics. The web application provides browser access to
employee records, organization hierarchy, performance reviews, promotions,
salary increments and HR reporting.

<a href="https://project-lw3ef.vercel.app/login"><img src="https://img.shields.io/badge/Open_MyHR-Web_Application-0078D4?style=for-the-badge" alt="Open MyHR web application" /></a>

[Windows desktop installer](https://github.com/ibrahimify/MyHR/releases/download/v1.0.2/MyHR-setup.exe) |
[Desktop installation guide](https://github.com/ibrahimify/MyHR/blob/thesis/README.md) |
[Acceptance matrix](docs/WEB_PARITY_ACCEPTANCE_2026-12-03.md)

## Access and usage

Open [the login page](https://project-lw3ef.vercel.app/login) and sign in with an
authorized hosted account. The hosted demonstration uses fictional employee data.
Desktop demonstration passwords do not grant access to the hosted application.
Self-service registration and platform-operator workflows are outside the current
release acceptance scope.

- Review headcount, workforce distribution and promotion trends on the dashboard.
- Search the employee directory and open profiles to review employment details,
  performance, promotions, commendations and sanctions.
- Inspect organization structure and reporting lines in the hierarchy view.
- Use the available approval, import, reporting and administration workflows
  according to the signed-in account's role.
- Select English, Hungarian or Arabic, including right-to-left layout, and choose
  a light or dark theme. Web preferences persist across browser reloads.

## Why a web version

The desktop application supports offline work with a local SQLite database. It
remains suitable for a single workstation that does not require a hosted service.

The web version provides access from different computers through a browser,
a centrally managed database and authenticated organization accounts. Deployment
updates the shared application without installing a new executable on each
workstation. This also separates the user interface from the API, allowing the
server to enforce permissions and organization boundaries.

Both interfaces reuse Python business services and SQLAlchemy models, reducing
duplication of HR calculations. Their presentation and deployment requirements
differ. Desktop and hosted databases are separate; there is no automatic data
synchronization between them.

| Area | Desktop | Web |
| --- | --- | --- |
| Interface | PySide6 Windows application | Next.js browser application |
| Data storage | Per-user SQLite database | Hosted PostgreSQL database |
| Access | Local accounts on one workstation | Supabase Auth and server-enforced roles |
| Connectivity | Offline operation | Network access to the frontend, API and Auth service |
| Updates | Install a new Windows release | Deploy the frontend and API; apply reviewed database migrations |

## Technology stack

| Technology | Role and rationale |
| --- | --- |
| Next.js, React and TypeScript | Route-based browser interface with reusable components and typed API integration. |
| CSS, Tailwind CSS and Lucide | Application styling, layout utilities and a consistent icon set. |
| FastAPI and Pydantic | Python HTTP API with request validation, dependency-based authorization and generated API schemas. |
| Shared Python services | Reuse the desktop's business rules and calculations behind the web API. |
| SQLAlchemy and Alembic | Database models, transaction handling and versioned schema migrations. SQLite supports isolated local development; PostgreSQL supports hosted operation. |
| Supabase PostgreSQL and Auth | Managed relational storage and account authentication. FastAPI verifies identity and resolves organization and role from server-owned profiles. |
| Vercel and Render | Separate hosting for the Next.js frontend and Python API, matching their different runtimes. |
| pytest, Playwright and GitHub Actions | Service regression tests, browser workflows and automated checks before deployment. |

Dependency versions are recorded in [frontend/package.json](frontend/package.json),
[frontend/package-lock.json](frontend/package-lock.json) and
[backend/requirements.txt](backend/requirements.txt).

## Walkthrough

![MyHR web walkthrough](docs/media/web/myhr-web-demo.gif)

[Watch or download the MP4 walkthrough](docs/media/web/myhr-web-demo.mp4) |
[Recording details and checksums](docs/media/web/myhr-web-demo.provenance.json)

The walkthrough shows genuine Chromium page interaction at normal playback speed.
An illustrative browser frame adds project and source-code tabs for context; it
is presentation artwork, not a recording of other open windows. The opening shows
the hosted login page without entering credentials, then switches to isolated local services for the populated
workflow demonstration. The local recording uses a read-only copy of fictional
desktop demonstration records, excluding private/contact fields and source
credentials. It does not demonstrate a hosted sign-in or modify the source database.

## Architecture

```text
Browser (Next.js on Vercel)
  | HTTPS requests with an access token
  v
FastAPI (Render) ---- token verification ---- Supabase Auth
  | organization and role checks
  v
Shared Python services / SQLAlchemy ---- PostgreSQL (Supabase)
```

The browser receives only public configuration. Database connection credentials
remain on the server. Hiding a browser control is not an authorization boundary;
API permissions and organization-scoped data access are enforced on the server.

| Directory | Purpose |
| --- | --- |
| `frontend/` | Next.js application and browser tests |
| `backend/` | FastAPI routes, Alembic migrations and API tests |
| `src/services/`, `src/database/` | Shared business services and models |
| `src/ui/` | Separate PySide6 desktop interface |
| `scripts/`, `docs/` | Maintenance tools, recording scripts and engineering evidence |

## Operations and limitations

The hosted application depends on Vercel, Render and Supabase availability.
The current free Render service can sleep while idle, so the first request may
require additional startup time. Free hosting does not provide an availability
or background-processing guarantee.

Use the reviewed [deployment configuration](docs/WEB_PREVIEW_DEPLOYMENT.md).
Back up the hosted database before applying schema changes. Apply Alembic
migrations against the intended web database, never the desktop database.
Frontend deployments do not back up or migrate the database. Closing the browser
does not delete server records; clearing browser storage removes local preferences
and session state. The desktop uninstaller does not affect hosted records.

Keep database URLs and privileged keys out of Git and browser bundles. Only the
Supabase publishable key belongs in public frontend configuration. Local
authentication is restricted to loopback development and must not be enabled on
public hosting. Read [SECURITY.md](SECURITY.md) for reporting guidance.

Administrator and HR workflows have recorded acceptance evidence. Registration,
email delivery, platform-operator access and production availability require
separate verification. See the [release record](docs/WEB_RELEASE_READINESS_2026-12-04.md),
[visual review](docs/WEB_POPULATED_VISUAL_REVIEW_2026-12-04.md) and
[control audit](docs/THESIS_WEB_CONTROL_AUDIT_2026-12-04.md) for tested scope and limits.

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

See the [documentation and public-service review](docs/WEB_DOCUMENTATION_REVIEW_2026-12-05.md)
for the latest availability checks and their limits.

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

## Documentation and issue reports

- [Deployment guidance](docs/WEB_PREVIEW_DEPLOYMENT.md)
- [Contribution guidelines](CONTRIBUTING.md)
- [Desktop User Guide (PDF)](https://github.com/ibrahimify/MyHR/blob/thesis/docs/guides/MyHR_User_Guide.pdf)
- [Desktop Developer Guide (PDF)](https://github.com/ibrahimify/MyHR/blob/thesis/docs/guides/MyHR_Developer_Guide.pdf)

The PDF guides describe the desktop application. Use this README and the web
acceptance documents for web setup and deployment differences.

Report reproducible defects through [GitHub Issues](https://github.com/ibrahimify/MyHR/issues).
Include the web revision or deployment URL, browser version, reproduction steps
and expected behavior. Remove personal data from screenshots and logs. Do not
upload employee databases, account passwords or service credentials.

## License

MyHR is licensed under the [MIT License](LICENSE). Third-party dependencies retain
their respective licenses. See [licensing information](docs/LICENSING_AND_IP.md).

## Project information

Thesis project at Budapest University of Technology and Economics, 2025-2026.

Developer: Muhammad Ibrahim Shoeb.

Supervisor: Dr. Husam Al-Magsoosi.

The `thesis` branch contains the standalone desktop release, and `web` contains
the hosted application. The `master` branch preserves the Project Laboratory
submission; research implementation and evidence remain on `research`.
