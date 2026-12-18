# MyHR Developer Guide

Build the desktop application, trace a business decision from the interface to the database, and verify changes before you package them. This guide follows desktop release `v1.0.2`. The separate browser edition is maintained on the `web` branch.

## Run the desktop application

Use Git and 64-bit Python 3.12 on Windows. Run these PowerShell commands from a directory where you want a separate development checkout. The `py` command is the Windows Python launcher.

```powershell
git clone --branch v1.0.2 https://github.com/ibrahimify/MyHR.git MyHR-dev
Set-Location MyHR-dev
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

The release tag gives you a reproducible baseline. Create a branch with `git switch -c my-change` before editing. The first source run initializes `myhr.db` in the checkout. Use the source-only demo accounts `admin` / `admin123` or `hr_officer` / `hr123` with disposable data. An installed copy uses its own database and first-run credentials.

If the window does not appear, run from PowerShell and read the traceback. Confirm the interpreter with `.\.venv\Scripts\python.exe --version` and run `.\.venv\Scripts\python.exe -m pip check`. For an interactive run, remove any `QT_QPA_PLATFORM=offscreen` override from that shell.

## Follow the architecture

The desktop process hosts the interface and the database access layer. `main.py` initializes the schema, constructs the Qt application, and opens sign-in. `src/ui/main_window.py` provides navigation. Page handlers call database helpers and the reporting service while SQLAlchemy maps application records to SQLite tables.

![UML component diagram showing the desktop UI, presentation support, database helpers, reporting, and ORM model dependencies](dev-assets/desktop-components-uml.svg)

- **Interface.** Use `src/ui/pages` for workflow changes. Reuse shared components, theme tokens, and translation keys for visible strings.
- **Business rules and storage.** Start in `src/database/connection.py` for progression, salary increments, session setup, audit logging, and schema initialization. See `src/database/models.py` for mapped entities and relationships.
- **Reporting.** `src/services/reporting_service.py` assembles report data and produces PDFs. Verify changes with a known filter and compare the preview and exported file.

[Browse the desktop startup code](https://github.com/ibrahimify/MyHR/blob/v1.0.2/main.py) and [database models](https://github.com/ibrahimify/MyHR/blob/v1.0.2/src/database/models.py), or [read the UI rules](https://github.com/ibrahimify/MyHR/blob/v1.0.2/docs/UI_RULES.md).

## Trace a promotion approval

Open `_approve_promotion` in `src/ui/pages/promotions.py`. The handler loads the employee, calculates time eligibility, and prepares the review dialog. The evidence shown can inform an operator’s decision. A review action opens the employee profile when navigation is available. The write path starts only after explicit approval.

![Promotion flow from eligibility and operator approval to the shared transaction](dev-assets/promotion-transaction.svg)

On approval, the handler assigns the next title, applies the destination title’s configured percentage to the current salary, adds a `PromotionHistory` row, and adds a `promotion.approve` audit event. The history, update, and audit event share the caller’s SQLAlchemy session and commit. The handler rolls back if the database operation fails. `log_action` takes a snapshot of the operator identity if it can resolve the account, so a later account rename does not change the stored name on that event.

Keep these two date operations separate. `_months_between` counts completed months by comparing day numbers. `_add_months` clamps to the last day of the destination month. For example, adding one month to January 31, 2025 gives February 28, while that same date pair gives zero completed months under `_months_between`.

```python
from datetime import datetime
from src.database.connection import _add_months, _months_between

start = datetime(2025, 1, 31)
forecast = _add_months(start, 1)
assert forecast == datetime(2025, 2, 28)
assert _months_between(start, forecast) == 0
```

[Read the promotion approval handler](https://github.com/ibrahimify/MyHR/blob/v1.0.2/src/ui/pages/promotions.py) and the [progression and audit helpers](https://github.com/ibrahimify/MyHR/blob/v1.0.2/src/database/connection.py).

<!-- pagebreak -->

## Manage local data and configuration

The source checkout uses its own `myhr.db`. The Windows launcher redirects the installed application to `%LOCALAPPDATA%\MyHR\myhr.db` before loading the interface. Installed Qt preferences use `HKCU\Software\MyHR\MyHR`. Keep test data, employee records, and backups out of commits, issue attachments, and installer inputs.

![UML deployment diagram showing the application runtime and SQLite database on a Windows workstation](dev-assets/desktop-deployment-uml.svg)

Desktop initialization calls `Base.metadata.create_all` and applies selected schema updates in `src/database/connection.py`. For a schema change, exercise both a fresh database and a disposable copy from the previous release. Verify that existing records survive and that running initialization twice has the intended result. Keep the desktop SQLite file separate from browser edition migrations.

Create a backup through Settings before changes to an installed data set. For maintenance using a manual filesystem copy, close the application, retain the original separately, and test with disposable data first. The desktop database is unencrypted and desktop hashes are unsalted SHA-256. Scope any use of real personnel records to an environment with appropriate storage and access protections.

[Read the installed Windows launcher](https://github.com/ibrahimify/MyHR/blob/v1.0.2/packaging/windows_launcher.py)

<!-- pagebreak -->

## Run checks and diagnose failures

Run the test suite from the desktop repository root. Qt’s offscreen plugin lets scripted widget tests run without a visible window. This setting applies to the current shell.

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

- For a progression or audit change, start with `tests.test_business_logic`. Check eligibility, history, and operator attribution together.
- For an interface or export change, use `tests.test_dashboard_smoke` and test the visible workflow with synthetic data. Look for navigation, error messages, and the result of canceling a dialog.
- For loading and responsiveness, use `tests.test_scale_smoke`. The fixture thresholds are regression guards for those scripted operations. Record independent timings if a release claim needs them.
- For setup and data paths, use `tests.test_windows_setup_ui` and `tests.test_windows_packaging` on Windows. Separately test an installed build as a Windows user.

If an unexpected database opens, confirm whether you started `main.py` or the installed executable before moving any files. If tests report missing Qt plugins, verify the dependencies in the active interpreter and compare your environment with the CI workflow.

[Read the desktop CI workflow](https://github.com/ibrahimify/MyHR/blob/v1.0.2/.github/workflows/ci.yml)

## Package and verify a Windows release

Use 64-bit Windows, Python 3.13, and Inno Setup 7 for the v1.0.2 packaging procedure. This example assumes that Inno Setup is at its default location. Run it from the desktop repository root.

```powershell
py -3.13 -m venv .venv-build
$python = ".\.venv-build\Scripts\python.exe"
& $python -m pip install -r packaging/requirements-windows-lock.txt
$compiler = "C:\Program Files (x86)\Inno Setup 7\ISCC.exe"
.\packaging\build-windows.ps1 -Python $python -InnoCompiler $compiler
```

Expect `dist/thesis-1.0.2/MyHR-setup.exe` for this release. Check its checksum and signature status with these commands. The published v1.0.2 installer is unsigned.

```powershell
Get-FileHash .\dist\thesis-1.0.2\MyHR-setup.exe -Algorithm SHA256
Get-AuthenticodeSignature .\dist\thesis-1.0.2\MyHR-setup.exe
```

Use a disposable Windows profile to check first-run setup, shortcuts, and sign-in. Exercise a synthetic record, restart, upgrade, and uninstall. Verify that retained database records survive as intended. Compare the public download’s hash with the release checksum and check the download from a signed-out browser. Report clean-machine installer checks separately from source tests.

[Read the Windows packaging instructions](https://github.com/ibrahimify/MyHR/blob/v1.0.2/packaging/README.md) and [view the desktop release and checksum](https://github.com/ibrahimify/MyHR/releases/tag/v1.0.2).

## Work on the separate browser edition

Check out the `web` branch in its own directory. Follow its setup instructions for Python 3.12, Node.js 20, and a disposable SQLite database with synthetic demo data. The Next.js frontend and FastAPI backend run in separate terminals. The desktop release checkout cannot serve as the browser edition’s source tree.

After starting the local backend, check its health and discover routes from the OpenAPI definition. Backend settings control the database URL, authentication mode, and CORS origins. Frontend settings select the API URL and authentication mode. Keep local authentication confined to development. Keep database and service credentials on the server for hosted environments.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/openapi.json |
  Select-Object -ExpandProperty paths
```

The hosted preview uses a Vercel frontend, a Render API, and Supabase for hosted identity and database. Before applying migrations, confirm the target is the intended web database and back it up. Confirm that hosted authentication, CORS, and the API URL are correct for the environment. The desktop and hosted databases stay separate.

[Set up and run the web branch](https://github.com/ibrahimify/MyHR/blob/web/README.md#local-development) and [read the hosted preview deployment instructions](https://github.com/ibrahimify/MyHR/blob/web/docs/WEB_PREVIEW_DEPLOYMENT.md).

## Report a reproducible issue

Include the desktop release or web commit, operating system, steps, expected behavior, and observed result. Use synthetic data in the reproduction and remove credentials and personal information from screenshots and logs.

[Open the MyHR issue tracker](https://github.com/ibrahimify/MyHR/issues)
