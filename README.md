# MyHR

MyHR is a Windows desktop application for employee records, organizational hierarchy, promotions, salary increments, commendations, sanctions, imports, and audit history. It runs locally with Qt and SQLite.

**Repository status:** `master` preserves the original Project Lab checkpoint. The current desktop release is **v1.0.2** on the [`thesis` branch](https://github.com/ibrahimify/MyHR/tree/thesis). The [v1.2.0 guides](docs/guides/README.md) describe that release, not the older checkpoint code on `master`.

<p align="center">
  <a href="https://github.com/ibrahimify/MyHR/releases/tag/v1.0.2">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/media/buttons/download-windows-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="docs/media/buttons/download-windows-light.svg">
      <img src="docs/media/buttons/download-windows-light.svg" alt="Download the Windows release" height="40">
    </picture>
  </a>
  &nbsp;&nbsp;
  <a href="https://ibrahimify.github.io/MyHR/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/media/buttons/open-website-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="docs/media/buttons/open-website-light.svg">
      <img src="docs/media/buttons/open-website-light.svg" alt="Open the product website" height="40">
    </picture>
  </a>
</p>

<p align="center">
  <sub>Download the v1.0.2 Windows installer for offline desktop use, or visit the product website for an overview and guides.</sub>
</p>

**Project Lab checkpoint walkthrough**

![MyHR desktop demonstration](docs/media/demo.gif)

### See the current desktop release

[Watch the 30-second walkthrough](https://github.com/ibrahimify/MyHR/blob/thesis/docs/media/demo/myhr_thesis_demo.gif) for the updated interface and expanded workflows. [Browse the matching source](https://github.com/ibrahimify/MyHR/tree/thesis).

## For organizations

MyHR brings employee records, organizational hierarchy, promotion and salary decisions, and audit history into one desktop workspace. It can be tailored to your approval rules, reporting needs, and deployment environment.

**Interested in MyHR for your organization?** Email [muhammadibrahimshoeb@gmail.com](mailto:muhammadibrahimshoeb@gmail.com?subject=MyHR%20for%20my%20organization) to discuss a version built around your needs.

## Choose the right source

| Branch | Purpose |
| --- | --- |
| [`master`](https://github.com/ibrahimify/MyHR/tree/master) | Preserved Project Lab checkpoint and original demonstration |
| [`thesis`](https://github.com/ibrahimify/MyHR/tree/thesis) | Desktop release source, packaging, tests, and current guides |
| [`thesis-writing`](https://github.com/ibrahimify/MyHR/tree/thesis-writing) | Submitted B.Sc. thesis and its figures |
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

## Checkpoint technology

| Layer | Implementation |
| --- | --- |
| Desktop runtime | Python 3.12 and PySide6 6.11.0 |
| Persistence | SQLite and SQLAlchemy 2.0.49 |
| Spreadsheet import | CSV and openpyxl 3.1.5 for XLSX |
| Interface icons | qtawesome 1.4.2 |
| Interface prototype | React, TypeScript, Vite, and Tailwind CSS in [`MockUI`](MockUI) |

The Python dependency versions are pinned in [`requirements.txt`](requirements.txt). The interface prototype has its own [`package.json`](MockUI/package.json).

## Workflow rules in this checkpoint

### Employees and hierarchy

New employees receive an identifier generated from the existing records. Initial title mapping assigns BSc to L7, MSc to L6, and PhD to L5. The `Other` track has annual salary increments but no main-level promotion. Organization units form a parent and child hierarchy from Organization through Division, Department, Unit, Team, and Position. An employee's reporting manager is stored separately from their organizational unit.

### Promotion progression

Promotion eligibility is calculated from the current rule and records in SQLite. The result is not stored as a separate countdown:

```text
months remaining = configured duration
                 - completed months in the current role
                 - commendation reductions
                 + active sanction delays
```

Commendations in the current role reduce the duration by one, three, or six months according to category. At most three commendations apply to an employee in a role period. Team awards skip recipients who have reached that limit. Unresolved sanctions in the current role add a delay of one to twelve months. Resolving a sanction retains its record and stops its delay from counting.

Commendations and sanctions receive generated references. The interface keeps active and resolved sanctions visible as separate states, and employee profiles retain the related history.

### Salary increments and audit history

Annual salary increments use a separate approval path from promotions. The dashboard identifies employees due for review. The approver can act on one employee or the full due list. Each title configures a percentage or fixed amount, and an approved change creates a salary increment history record.

The audit log records the operator's username and name at the time of an action when the account can be resolved. This snapshot keeps the recorded identity readable after an account rename. The log also stores action, target, description, and available before and after values. The application writes audit entries with the related operation where implemented. SQLite itself does not make these rows tamper-proof.

### Import, export, and backup

The import screen accepts CSV and XLSX files, previews validation results, and imports valid rows after review. Administrators can export employee data to CSV and save a copy of the SQLite database from Settings. The CSV export covers employee data. Keep a database backup when related history and organizational records must be recoverable.

### Language and administrator settings

The sign-in screen offers English, Hungarian, and Arabic. Arabic switches the Qt layout to right-to-left. The chosen language stays in the running process when the user signs out and returns to sign-in. A new process starts with the default language.

Settings lets an administrator manage accounts, organization text, salary ranges, promotion durations, annual increment rules, exports, and backups. HR officers use the daily workflow screens without access to Settings.

## Role access

| Capability | Administrator | HR officer |
| --- | --- | --- |
| Dashboard and employee records | Yes | Yes |
| Hierarchy, promotions, commendations, and sanctions | Yes | Yes |
| Audit log and import | Yes | Yes |
| Settings, account management, employee CSV export, and backup | Yes | No |

Employees are records in this checkpoint. They do not have application accounts. The navigation and Settings entry points enforce the administrator restriction. Review authorization in the current release source before adapting this checkpoint for another environment.

## Database tables

| Table | Stored data |
| --- | --- |
| `system_user` | Administrator and HR officer accounts |
| `org_unit` | Organizational units and parent relationships |
| `employee` | Personal and employment records |
| `title` | Levels, salary ranges, and increment configuration |
| `promotion_rule` | Configured level transitions and durations |
| `promotion_history` | Applied promotions |
| `commendation` | Awards, categories, and month reductions |
| `commendation_employee` | Award recipients |
| `sanction` | Delays and resolution state |
| `salary_increment_history` | Approved pay changes |
| `audit_log` | Operator and action details |

The schema is defined in [`src/database/models.py`](src/database/models.py). Session setup, initialization, and progression calculations are in [`src/database/connection.py`](src/database/connection.py).

## Design choices

| Choice | Reason |
| --- | --- |
| Calculate promotion status when it is requested | Prevent a stored countdown from becoming stale |
| Approve salary increments in the interface | An offline desktop process has no background approval service |
| Keep employee records separate from system accounts | Only administrators and HR officers sign in |
| Deactivate accounts instead of removing their audit references | Preserve the relationship between historical actions and operators |
| Recreate selected pages when navigating | Refresh dashboard, employee, promotion, and audit views after changes |

## Interface prototype

The [`MockUI`](MockUI) directory contains the earlier browser-based interface reference. It is a prototype, not the hosted web edition. Use Node.js 20 and npm to run it:

```powershell
Set-Location MockUI
npm install
npm run dev
```

Open the address printed by Vite. Run `npm run build` in the same directory to check the prototype build.

## Hosted web edition

The browser edition is maintained on the [`web` branch](https://github.com/ibrahimify/MyHR/tree/web). Its [welcome page](https://project-lw3ef.vercel.app/welcome) and [sign-in page](https://project-lw3ef.vercel.app/login) are separate from this desktop checkpoint. The hosted preview uses synthetic data. Desktop demonstration credentials do not authenticate to the hosted service.

For deployment and local setup, use the [web branch README](https://github.com/ibrahimify/MyHR/blob/web/README.md) and its [deployment guide](https://github.com/ibrahimify/MyHR/blob/web/docs/WEB_PREVIEW_DEPLOYMENT.md).

## Historical project notes

The Project Lab handoff identified the following work. This list records the checkpoint plan. It does not describe the status of the later release.

- Configurable promotion and allowance policies
- Audit comparison views and yearly PDF reports
- Stronger input validation and email reminders
- Dark mode and wider language support
- A standalone Windows installer and automated tests
- Encrypted backups and formal database migrations

The [presentation script](teleprompter.html) is preserved with the checkpoint. The Project Lab work was developed by Muhammad Ibrahim Shoeb under the supervision of Dr. Husam Al-Maghoosi.
