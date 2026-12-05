# MyHR - Employee Management

MyHR is a desktop application for offline employee records,
organization hierarchy, performance reviews, promotions, salary increments,
commendations, sanctions, imports, exports and HR reports. It runs locally with
SQLite; no server or Python installation is needed for the Windows installer.

<a href="https://github.com/ibrahimify/MyHR/releases/download/v1.0.2/MyHR-setup.exe"><img src="https://img.shields.io/badge/Download_for_Windows-MyHR_1.0.2-0078D4?style=for-the-badge" alt="Download for Windows" /></a>

[Release notes](https://github.com/ibrahimify/MyHR/releases/tag/v1.0.2) |
[Installer SHA-256](https://github.com/ibrahimify/MyHR/releases/download/v1.0.2/MyHR-setup.exe.sha256)

## Install and first launch

1. Download and run **MyHR-setup.exe**. Follow the installation wizard; the desktop
   shortcut is optional. Installation is for your Windows account.
2. Open **MyHR** from the Start Menu or the desktop shortcut.
3. On a new installation, choose administrator and HR officer passwords.
   Strong-password advice is optional; there is no minimum length or required
   complexity. Sign in as `admin` or `hr_officer` with the password you chose. Existing installations retain their accounts and passwords.

The installer is **unsigned**. Windows may display an unknown-publisher or
SmartScreen warning. Compare the downloaded file with the release checksum:

```powershell
Get-FileHash .\MyHR-setup.exe -Algorithm SHA256
```

Targets **64-bit Windows 10 version 1809 or later and Windows 11**, matching
[Qt's supported Windows platforms](https://doc.qt.io/qtforpython-6.11/overviews/qtdoc-windows.html).
32-bit Windows and native ARM builds are not provided. A clean Windows machine
without development dependencies was not available for verification.

## Basic use

- Start with the dashboard, then add or import employees. Open an employee profile
  to manage employment details and review performance history.
- Use hierarchy, promotions, commendations and sanctions for the HR workflow.
  Salary increments have a separate approval process and audit trail.
- Administrators manage salary levels, accounts, backups, exports and reports
  in Settings. HR officers have the existing restricted access.
- Choose English, Hungarian or Arabic and switch between light and dark themes
  in the application. The current desktop starts in English and the light theme
  on each launch.

## Data, updates and uninstall

The installed database is **`%LOCALAPPDATA%\MyHR\myhr.db`**. Program files normally
live in `%LOCALAPPDATA%\Programs\MyHR`; Qt preferences use
`HKEY_CURRENT_USER\Software\MyHR\MyHR`.

No personal database or employee dataset is bundled. The source checkout's
`myhr.db` is separate and is not imported automatically. Use the application's
backup facility before moving data or updating an existing installation.

To update, close MyHR and run the new installer under the same Windows account,
using the existing installation location. To uninstall, use Windows **Installed
apps > MyHR > Uninstall**. Updates and uninstall preserve the per-user database;
reinstalling reconnects to it. Keep independent backups of important HR data.

This is a local, single-computer application. Existing password storage uses
unsalted SHA-256 hashes, and the SQLite database is not encrypted. Protect the
Windows account and its backups accordingly.

## Application walkthrough

![MyHR desktop walkthrough](docs/media/demo/myhr_thesis_demo.gif)

[Watch the MP4 walkthrough](docs/media/demo/myhr_thesis_demo.mp4).
The walkthrough uses fictional employee data.

## Developer: run from source

Use Python 3.12 or later and a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Source runs use `myhr.db` in the checkout. A fresh source database retains the
development accounts `admin` / `admin123` and `hr_officer` / `hr123`; installed
first-time setup instead asks you to choose passwords.

```powershell
python -m unittest discover -s tests
```

See [Windows packaging](packaging/README.md), [UI rules](docs/UI_RULES.md),
[QA checklist](docs/QA_CHECKLIST.md), [User Guide](docs/guides/MyHR_User_Guide.pdf)
and [Developer Guide](docs/guides/MyHR_Developer_Guide.pdf).

Thesis project at Budapest University of Technology and Economics, 2025-2026.

Developer: Muhammad Ibrahim Shoeb.

Supervisor: Dr. Husam Al-Magsoosi.
