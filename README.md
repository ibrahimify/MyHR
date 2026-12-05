# MyHR - Web Application

MyHR is a human resources management application developed at Budapest University
of Technology and Economics. The web application provides browser access to
employee records, organization hierarchy, performance reviews, promotions,
salary increments and HR reporting.

<a href="https://project-lw3ef.vercel.app/login"><img src="https://img.shields.io/badge/Open_MyHR-Web_Application-0078D4?style=for-the-badge" alt="Open MyHR web application" /></a>

[Website](https://ibrahimify.github.io/MyHR/) | [Web app](https://project-lw3ef.vercel.app/login)

[Windows desktop installer](https://github.com/ibrahimify/MyHR/releases/download/v1.0.2/MyHR-setup.exe) |
[Desktop installation guide](https://github.com/ibrahimify/MyHR/blob/thesis/README.md)

## Usage

Open [the login page](https://project-lw3ef.vercel.app/login) and sign in with an
authorized hosted account. The hosted demonstration uses fictional employee data.
Desktop demonstration passwords do not grant access to the hosted application.

- Review headcount, workforce distribution and promotion trends on the dashboard.
- Search the employee directory and open profiles to review employment details,
  performance, promotions, commendations and sanctions.
- Inspect organization structure and reporting lines in the hierarchy view.
- Use the available approval, import, reporting and administration workflows
  according to the signed-in account's role.
- Select English, Hungarian or Arabic, including right-to-left layout, and choose
  a light or dark theme. Web preferences persist across browser reloads.

## Desktop and web

The desktop application works offline with a local SQLite database. The web
application provides access from multiple computers through a browser, with
centralized storage and account management. Web updates are deployed centrally
without installing software on each workstation.

Both versions reuse Python business services and SQLAlchemy models to keep HR
calculations consistent. Desktop and hosted databases are separate and do not
synchronize automatically.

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

[Watch the walkthrough](docs/media/web/myhr-web-demo.mp4)

The walkthrough uses fictional data and an illustrative browser frame.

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
