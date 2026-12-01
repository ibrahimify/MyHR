# Windows installer

The installer is built on 64-bit Windows with Python 3.13 and the dependencies
in `packaging/requirements-windows-lock.txt`. Activate an isolated virtual
environment, install that lock file, and run:

```powershell
./packaging/build-windows.ps1 -InnoCompiler 'C:\path\to\ISCC.exe'
```

The build produces `dist/MyHR-setup.exe`. Inno Setup 7.1.1 and PyInstaller
6.22.3 were used for the current verification. The dependency versions are
pinned, but build output has not been established as bit-for-bit reproducible.
Build output and the installer are unsigned unless a publisher signs them
separately. Do not describe an unsigned build as signed or trusted.
The distribution includes Python and dependency metadata and license notices;
distribution must still respect the terms of each included component, including
Qt for Python. The user-facing app is not presented as commercially licensed.

Installation is per user and does not require administrator privileges. The
first launch asks for distinct admin and HR officer passwords, each at least 12
characters. Account data is stored in `%LOCALAPPDATA%\MyHR\myhr.db`; uninstall
leaves this database intact. Back it up before changing or removing the app.
The first-run database is created atomically, and existing databases are never
overwritten. If a built-in account is removed or renamed, startup recreates it
inactive with a random password instead of restoring a known default.
An existing database is preserved as-is: accounts that still use legacy default
passwords must be changed by their users; installation does not rotate them.

The existing desktop authentication stores unsalted SHA-256 password hashes;
strong first-run passwords do not make that a modern password-hashing scheme.
Use the desktop only where its local data and device are appropriately
protected. This packaging work does not change the hosted authentication model.

Verification evidence and artifact status belong in `WEB_COMPLETION_RESUME.md`.
Do not publish an artifact until the built application and installer lifecycle
have been tested and its checksum has been recorded.

The 2026-12-01 local build passed first-run authentication, install, upgrade,
uninstall, profile preservation and a synthetic review worker smoke. Its SHA-256
is 908f4be137fffd4aa45ac65fe611ca2ed00db263b61848d850e3218ec20695ee.
It remains unsigned and was not yet published at this checkpoint.
