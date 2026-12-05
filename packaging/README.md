# Windows packaging

The desktop is bundled with PyInstaller and installed per user with Inno Setup.
Build on 64-bit Windows. The release build uses Python 3.13; application
dependencies match the desktop requirements. The release installer was compiled
with Inno Setup 7.1.1, retaining the existing installer approach and AppId.

```powershell
python -m venv .venv-build
.\.venv-build\Scripts\python.exe -m pip install -r packaging/requirements-windows-lock.txt
.\packaging\build-windows.ps1 -Python .\.venv-build\Scripts\python.exe -InnoCompiler "C:\Program Files (x86)\Inno Setup 7\ISCC.exe"
```

Output: `dist/thesis-1.0.2/MyHR-setup.exe`. No Python installation is needed
on the user's computer. The bundle includes Qt, the Python runtime, application
assets, dependency notices and the existing desktop migrations. It excludes
source databases, environment files, development tools and unused ML packages.

The installed launcher binds the desktop database module to
`%LOCALAPPDATA%\MyHR\myhr.db` before importing the UI. New installations use the
monochrome account-setup screen. Password length and complexity advice is optional;
only nonempty passwords and matching confirmations are required. Existing databases and passwords
are retained. The installer does not import the source checkout's database.
Qt preferences continue to use `HKCU\Software\MyHR\MyHR`.

`generate_brand_assets.py` renders the source SVG into the multi-size Windows icon
and wizard artwork. The destination Browse button uses the Windows Explorer-style
folder picker. The install wizard uses the Windows 11 style with a resizable layout.

Keep the installer AppId stable for upgrades. User data is outside the installation
directory, and no uninstall deletion rule targets it. Start Menu integration,
the optional desktop shortcut, application icon and uninstaller are defined in
`MyHR.iss`. There is no license-acceptance page or paid signing requirement.
Included third-party notices remain applicable.

Before publishing:

```powershell
python -m unittest discover -s tests
Get-FileHash dist/thesis-1.0.2/MyHR-setup.exe -Algorithm SHA256
Get-AuthenticodeSignature dist/thesis-1.0.2/MyHR-setup.exe
```

Test the actual installer, shortcuts, first launch, disposable employee workflows,
restart, upgrade and uninstall. Compare user-data hashes around installer actions.
Then download through the published README link without GitHub authentication,
compare its checksum and install/launch that downloaded file. Report clean-machine
and manual checks separately from source tests and restricted-PATH launch checks.
