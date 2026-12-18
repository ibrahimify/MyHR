# MyHR

MyHR is a Windows desktop application for employee records, organizational hierarchy, promotions, salary increments, commendations, sanctions, imports, and audit history. It runs locally with Qt and SQLite.

**Repository status:** `master` preserves the original Project Lab checkpoint. The current desktop release is **v1.0.2** on the [`thesis` branch](https://github.com/ibrahimify/MyHR/tree/thesis). The [v1.2.0 guides](docs/guides/README.md) describe that release, not the older checkpoint code on `master`.

[Download the Windows release](https://github.com/ibrahimify/MyHR/releases/tag/v1.0.2) · [Open the product website](https://ibrahimify.github.io/MyHR/) · [Read the guides](docs/guides/README.md)

![MyHR desktop demonstration](docs/media/demo.gif)

## Choose the right source

| Branch | Purpose |
| --- | --- |
| [`master`](https://github.com/ibrahimify/MyHR/tree/master) | Preserved Project Lab checkpoint and original demonstration |
| [`thesis`](https://github.com/ibrahimify/MyHR/tree/thesis) | Desktop release source, packaging, tests, and current guides |
| [`web`](https://github.com/ibrahimify/MyHR/tree/web) | Separate Next.js and FastAPI browser edition |
| [`research`](https://github.com/ibrahimify/MyHR/tree/research) | Policy-aware anomaly detection research |

The [public website](https://ibrahimify.github.io/MyHR/) is built from [`feat/landing-page`](https://github.com/ibrahimify/MyHR/tree/feat/landing-page). The browser edition has its own setup and data store. The desktop guides do not apply to its deployment.

## Run the `master` checkpoint

Use 64-bit Windows, Git, and Python 3.12. Run these commands in PowerShell:

```powershell
git clone --branch master https://github.com/ibrahimify/MyHR.git
Set-Location MyHR
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

The application creates `myhr.db` in the checkout on first run. This checkpoint seeds the following demonstration accounts:

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `admin` | `admin123` |
| HR officer | `hr_officer` | `hr123` |

These credentials are specific to source runs of this checkpoint. The v1.0.2 installer asks for passwords during first-time setup. Keep the checkpoint limited to synthetic data.

To populate a disposable database with demonstration records, run:

```powershell
.\.venv\Scripts\python.exe scripts/seed_demo_company.py
```

The seed script resets the local database. Copy `myhr.db` to a safe location first if you need to keep its contents.

## What the checkpoint covers

- Employee records, search, profiles, and CSV or XLSX import
- Organizational units and reporting relationships
- Promotion eligibility, commendations, sanctions, and annual salary increments
- Administrator and HR officer access with English, Hungarian, and Arabic interface text
- Audit history, employee export, and local database backup

| Area | Source | Responsibility |
| --- | --- | --- |
| Startup | [`main.py`](main.py) | Initialize SQLite and launch the Qt interface |
| Interface | [`src/ui`](src/ui) | Screens, navigation, and user actions |
| Business rules and storage | [`src/database`](src/database) | SQLAlchemy models, sessions, and HR calculations |
| Language and preferences | [`src/core`](src/core) | Translation and application settings |
| Demo data | [`scripts/seed_demo_company.py`](scripts/seed_demo_company.py) | Reset and populate a synthetic company |

## Documentation

Guide edition **v1.2.0** covers desktop release **v1.0.2**. The files are mirrored on `master` for discovery. Follow the [`thesis` branch](https://github.com/ibrahimify/MyHR/tree/thesis) when you need source code that matches the guides.

| Guide | PDF | Word | Source |
| --- | --- | --- | --- |
| User Guide | [Read](docs/guides/v1.2.0/MyHR_User_Guide.pdf) | [Download](docs/guides/v1.2.0/MyHR_User_Guide.docx) | [Markdown](docs/guides/v1.2.0/User_Guide.md) |
| Developer Guide | [Read](docs/guides/v1.2.0/MyHR_Developer_Guide.pdf) | [Download](docs/guides/v1.2.0/MyHR_Developer_Guide.docx) | [Markdown](docs/guides/v1.2.0/Developer_Guide.md) |

The [guide index](docs/guides/README.md) explains the version boundary. The [build instructions](scripts/guides/README.md) describe how to regenerate the Word and PDF files.

## Data and verification

The checkpoint stores records in an unencrypted local SQLite file and uses known demonstration passwords. Use fictional employee data. Store backups outside the checkout and restrict access to exported files.

The `master` checkpoint does not contain the later automated desktop test suite. For release validation, use the [v1.0.2 source and tests](https://github.com/ibrahimify/MyHR/tree/thesis) together with the [Developer Guide](docs/guides/v1.2.0/MyHR_Developer_Guide.pdf).

MyHR began as a Project Lab submission at Budapest University of Technology and Economics. This branch remains available as a reproducible snapshot while later work continues on separate branches.
