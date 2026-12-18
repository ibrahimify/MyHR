# MyHR - Employee Management

MyHR is a desktop application for offline employee records,
organization hierarchy, performance reviews, promotions, salary increments,
commendations, sanctions, imports, exports and HR reports. It runs locally with
SQLite; no server or Python installation is needed for the Windows installer.

<a href="https://github.com/ibrahimify/MyHR/releases/download/v1.0.2/MyHR-setup.exe"><img src="https://img.shields.io/badge/Download_for_Windows-MyHR_1.0.2-0078D4?style=for-the-badge" alt="Download for Windows" /></a>

[Website](https://ibrahimify.github.io/MyHR/) | [Web app](https://project-lw3ef.vercel.app/login)

[Release notes](https://github.com/ibrahimify/MyHR/releases/tag/v1.0.2) |
[Installer SHA-256](https://github.com/ibrahimify/MyHR/releases/download/v1.0.2/MyHR-setup.exe.sha256)

## Installation

1. Download and run **MyHR-setup.exe**. Follow the installation wizard; the desktop
   shortcut is optional. Installation is for your Windows account.
2. Open **MyHR** from the Start Menu or the desktop shortcut.
3. On a new installation, choose administrator and HR officer passwords.
   Strong-password advice is optional; there is no minimum length or required
   complexity. Sign in as `admin` or `hr_officer` with the corresponding password.
   Existing installations retain their accounts and passwords.

The installer is **unsigned**. Windows may display an unknown-publisher or
SmartScreen warning. Compare the downloaded file with the release checksum:

```powershell
Get-FileHash .\MyHR-setup.exe -Algorithm SHA256
```

Targets **64-bit Windows 10 version 1809 or later and Windows 11**, matching
[Qt's supported Windows platforms](https://doc.qt.io/qtforpython-6.11/overviews/qtdoc-windows.html).
32-bit Windows and native ARM builds are not provided. A clean Windows machine
without development dependencies was not available for verification.

## Usage

- Start with the dashboard, then add or import employees. Open an employee profile
  to manage employment details and review performance history.
- Use hierarchy, promotions, commendations and sanctions for the HR workflow.
  Salary increments have a separate approval process and audit trail.
- Administrators manage salary levels, accounts, backups, exports and reports
  in Settings. HR officers have the existing restricted access.
- Choose English, Hungarian or Arabic and switch between light and dark themes
  in the application.

## Data storage and maintenance

The Windows installer separates application files from user data:

| Component | Location |
| --- | --- |
| Application files | `%LOCALAPPDATA%\Programs\MyHR` by default, or the selected installation directory |
| Application database | `%LOCALAPPDATA%\MyHR\myhr.db` |
| Qt preferences | `HKEY_CURRENT_USER\Software\MyHR\MyHR` |

The database belongs to the current Windows user. The installer does not include
employee records or import the source checkout's `myhr.db`.

### Backups

Use **Settings** to create a database backup before an update or data migration.
Store backups outside the installation directory and retain an independent copy.
Close MyHR before manually copying or replacing database files.

### Updates

Close MyHR, download the new installer from
[GitHub Releases](https://github.com/ibrahimify/MyHR/releases), and verify its
SHA-256 checksum. Run the installer under the same Windows account and select
the existing installation directory. Updates retain the per-user database and
existing account credentials.

### Uninstallation

Open Windows **Settings > Apps**, select **MyHR**, and choose **Uninstall**.
Uninstallation removes the application and its shortcuts while retaining the
per-user database. Reinstallation under the same Windows account uses that
retained database. Back up the database before removing any retained data manually.

## Security and limitations

MyHR stores data locally in an unencrypted SQLite database. Account passwords
currently use unsalted SHA-256 hashes. Protect the Windows account, database
files and backups from unauthorized access.

The application is intended for use on a single computer. It does not provide
a shared server or multi-computer synchronization. Language and theme selections
currently reset to English and the light theme on each launch.

## Verification

Version 1.0.2 passed 50 automated desktop tests and GitHub CI. Manual checks
covered installation, folder selection, account setup, sign-in and the desktop
workflows. The public README download was verified without authentication;
the downloaded installer matched the published checksum, installed successfully
and launched through the Start Menu shortcut. Upgrade and restart checks
preserved the existing database.

A clean Windows environment without development tools was unavailable.
Uninstall and data-preservation checks passed for version 1.0.1. Version 1.0.2
retains the same uninstall rules; its uninstall was not repeated against the
existing user installation.

## Application walkthrough

![MyHR desktop walkthrough](docs/media/demo/myhr_thesis_demo.gif)

[Watch the MP4 walkthrough](docs/media/demo/myhr_thesis_demo.mp4).
The walkthrough uses fictional employee data.

## Development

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

For installer builds, see [Windows packaging](packaging/README.md).

## Documentation

Guide edition **1.2.0** covers the MyHR **1.0.2** desktop release.

| Guide | PDF | Word |
| --- | --- | --- |
| User Guide | [Read the User Guide](docs/guides/v1.2.0/MyHR_User_Guide.pdf) | [Download User Guide as Word](docs/guides/v1.2.0/MyHR_User_Guide.docx) |
| Developer Guide | [Read the Developer Guide](docs/guides/v1.2.0/MyHR_Developer_Guide.pdf) | [Download Developer Guide as Word](docs/guides/v1.2.0/MyHR_Developer_Guide.docx) |

- [Guide editions and archive](docs/guides/README.md)
- [UI rules](docs/UI_RULES.md)
- [QA checklist](docs/QA_CHECKLIST.md)

## Issue reports

Report reproducible defects through
[GitHub Issues](https://github.com/ibrahimify/MyHR/issues). Include the application
version, Windows version, reproduction steps and expected behavior. Remove
personal information from screenshots and logs. Do not upload employee databases,
passwords or other credentials.

## Licensing and third-party notices

MyHR is licensed under the [MIT License](LICENSE).

Third-party components retain their own licenses, including the
[Lucide icon license](src/ui/assets/icons/lucide/LICENSE)
and [Qt license notices](packaging/licenses/qt/README.md). The Windows distribution
also includes runtime and dependency notices.

## Project information

Thesis project at Budapest University of Technology and Economics, 2025-2026.

Developer: Muhammad Ibrahim Shoeb.

Supervisor: Dr. Husam Al-Magsoosi.
