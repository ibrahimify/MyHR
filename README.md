# MyHR - Engineering

[Product website](https://ibrahimify.github.io/MyHR/) ·
[Use web version](https://project-lw3ef.vercel.app/login) ·
[Download Windows Setup](https://github.com/ibrahimify/MyHR/releases/download/v1.0.2/MyHR-setup.exe)

The product presentation is published separately through GitHub Pages. This
README covers implementation, development, deployment and operational constraints.
See [landing page engineering](landing/README.md) for its static build and visual
provenance.

MyHR implements employee records, organizational hierarchy, performance reviews,
promotions, salary increments and HR reporting through separate desktop and web
interfaces. The product website is isolated from application functionality.

## Architecture

Desktop uses Python, PySide6 and local SQLite. The Next.js/React/TypeScript web
frontend calls a FastAPI API. Both editions reuse Python business services and
SQLAlchemy models. Hosted storage and authentication use Supabase PostgreSQL
and Auth; desktop and web databases do not synchronize automatically.

Source locations: `src/` (desktop and shared services), `backend/` (API),
`frontend/` (browser app), `packaging/` (Windows distribution), `landing/` (website).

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

## Deployment and data

The frontend runs on Vercel, the API on Render, and the database and authentication
on Supabase. The free Render service may take additional time to start after idle
periods. Hosted use requires a network connection.

Back up the web database before schema changes. Apply migrations only to the
intended web database. Keep database credentials and privileged keys on the
server. Local authentication must not be enabled on public hosting.

See [deployment guidance](docs/WEB_PREVIEW_DEPLOYMENT.md) for configuration.

## Local development

Use Python 3.12 and Node.js 20, matching CI. Start at the repository root.
Keep private environment files and databases untracked. Never run web migrations
against desktop `myhr.db`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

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

```powershell
python -m unittest discover -s tests
python -m pytest backend/tests -q
Set-Location frontend
npm run lint
npm run build
npm run test:e2e
```

Browser tests require the documented isolated API/test setup. Do not run mutation
tests against production. Existing release results, environment scope and known
limits are documented in [release readiness](docs/WEB_RELEASE_READINESS_2026-12-04.md).

The [landing workflow](.github/workflows/landing-pages.yml) validates a public
static allowlist and checks seven browser widths, mobile navigation, fonts,
assets, reduced motion and content with JavaScript disabled before deployment.
It does not build or change the existing hosted application.

## Documentation

- [Deployment guidance](docs/WEB_PREVIEW_DEPLOYMENT.md)
- [Contribution guidelines](CONTRIBUTING.md)
- [Desktop User Guide (PDF)](https://github.com/ibrahimify/MyHR/blob/thesis/docs/guides/MyHR_User_Guide.pdf)
- [Desktop Developer Guide (PDF)](https://github.com/ibrahimify/MyHR/blob/thesis/docs/guides/MyHR_Developer_Guide.pdf)

The PDF guides describe the desktop application.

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
