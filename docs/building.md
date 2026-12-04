# Building KeyMaster

## Development requirements

- Windows 10 or 11 (64-bit)
- Python 3.10 or newer; Python 3.13 is recommended
- PySide6 6.7 or newer
- Pillow 10 or newer (icon generation)
- PyInstaller 6 (standalone build)
- Inno Setup 6 or 7 (installer build, optional)

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run from source

```powershell
python main.py
```

Or, without a console window:

```powershell
pythonw KeyMaster.pyw
```

`Launch KeyMaster.bat` prefers `dist\KeyMaster\KeyMaster.exe` when a packaged
build exists and otherwise falls back to the source launcher.

## Tests

The functional suite uses an isolated data directory and Qt's offscreen
platform:

```powershell
python tests\test_functional.py
```

All checks should end with `All functional checks passed.`

Optional visual smoke scripts:

```powershell
python tests\smoke_training.py
python tests\visual_training.py
python tests\screenshots.py
```

`tests\screenshots.py` regenerates the documentation screenshots in
`docs\screenshots`.

## Build the standalone application

```powershell
powershell -ExecutionPolicy Bypass -File build_windows.ps1
```

The script runs the functional tests unless `-SkipTests` is supplied, builds
with PyInstaller, verifies `dist\KeyMaster\KeyMaster.exe`, and creates the
source archive.

Equivalent manual build:

```powershell
python -m PyInstaller --clean --noconfirm KeyMaster.spec
```

Outputs:

```text
dist\KeyMaster\KeyMaster.exe
dist\KeyMaster\_internal\
dist\KeyMaster-1.0.0-source.zip
```

The whole `dist\KeyMaster` folder is required; do not distribute the EXE on its
own.

## Build the installer

Install Inno Setup 7 (or 6), then run:

```powershell
powershell -ExecutionPolicy Bypass -File build_installer.ps1
```

Or build the application and installer in one step:

```powershell
powershell -ExecutionPolicy Bypass -File build_installer.ps1 -Build
```

The script uses `ISCC_PATH` when set; otherwise it looks for Inno Setup in the
usual per-user and machine-wide locations.

Output:

```text
dist\installer\KeyMaster-1.0.0-Setup.exe
```

The installer is per-user (`PrivilegesRequired=lowest`), installs under
`%LOCALAPPDATA%\Programs\KeyMaster`, and includes:

- the complete application bundle;
- documentation and licence texts;
- the complete corresponding source archive in `source\`.

## Installer test

Use a test account or a disposable Windows profile:

```powershell
$setup = "dist\installer\KeyMaster-1.0.0-Setup.exe"
Start-Process $setup -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART" -Wait

$app = "$env:LOCALAPPDATA\Programs\KeyMaster\KeyMaster.exe"
Test-Path $app
Start-Process $app

& "$env:LOCALAPPDATA\Programs\KeyMaster\unins000.exe" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART
```

Confirm that no UAC prompt appears, the Start Menu shortcut works, and your
profiles survive an uninstall/reinstall cycle.

## Versioning

The application version is defined in `keymaster\__init__.py` and repeated in:

- `installer\version_info.txt` (Windows file metadata)
- `installer\KeyMaster.iss` (`MyAppVersion`)
- `CHANGELOG.md`
- release notes and the installer filename

Update all of them together. The current version is **1.0.0**.

## Source archive

The complete corresponding source is produced by:

```powershell
python tools\make_source_bundle.py
```

The archive contains the application package, tests, tools, documentation,
licence texts, PyInstaller and Inno Setup definitions, and launchers. It
excludes build output, caches, the upstream KTouch reference checkout and the
legacy KDE artwork that KeyMaster does not use.

## Code signing

No Authenticode certificate is configured in this repository. Without one,
Windows SmartScreen will show an unknown-publisher warning. To sign a release,
provide a certificate and add a signing step after PyInstaller and Inno Setup,
for example with `signtool.exe sign /fd SHA256 /tr <timestamp-url> /td SHA256`.
