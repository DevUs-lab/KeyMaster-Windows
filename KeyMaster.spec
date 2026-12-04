# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build definition for KeyMaster.

Build with:
    python -m PyInstaller --clean --noconfirm KeyMaster.spec

The application is built as a self-contained folder (``dist/KeyMaster``),
which starts faster than a one-file executable and keeps Qt plugins readable.

The installer adds the user documentation, licence notices and the complete
source archive to the installed application.  The source archive is produced
by ``tools/make_source_bundle.py``.
"""

from pathlib import Path

project_root = Path(SPECPATH)
assets = project_root / "keymaster" / "assets"

datas = [
    (str(assets / "courses"), "keymaster/assets/courses"),
    (str(assets / "keyboardlayouts"), "keymaster/assets/keyboardlayouts"),
    (str(assets / "sounds"), "keymaster/assets/sounds"),
    (str(assets / "keymaster-logo.png"), "keymaster/assets"),
    (str(assets / "keymaster.ico"), "keymaster/assets"),
    (str(assets / "check-white.png"), "keymaster/assets"),
    (str(project_root / "README.md"), "docs"),
    (str(project_root / "COPYING"), "docs"),
    (str(project_root / "LICENSE"), "docs"),
    (str(project_root / "THIRD-PARTY-NOTICES.md"), "docs"),
    (str(project_root / "CHANGELOG.md"), "docs"),
]
if (project_root / "docs").is_dir():
    datas.append((str(project_root / "docs"), "docs"))
if (project_root / "licenses").is_dir():
    datas.append((str(project_root / "licenses"), "licenses"))

a = Analysis(
    ["main.py"],
    pathex=[str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "PySide6.QtCharts",
        "PySide6.QtMultimedia",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6.Qt3DAnimation",
        "PySide6.Qt3DCore",
        "PySide6.Qt3DExtras",
        "PySide6.Qt3DInput",
        "PySide6.Qt3DLogic",
        "PySide6.Qt3DRender",
        "PySide6.QtBluetooth",
        "PySide6.QtDesigner",
        "PySide6.QtHelp",
        "PySide6.QtNfc",
        "PySide6.QtOpenGLFunctions",
        "PySide6.QtPdf",
        "PySide6.QtPositioning",
        "PySide6.QtQml",
        "PySide6.QtQuick",
        "PySide6.QtRemoteObjects",
        "PySide6.QtSensors",
        "PySide6.QtSerialPort",
        "PySide6.QtSql",
        "PySide6.QtTest",
        "PySide6.QtWebChannel",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebSockets",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="KeyMaster",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(assets / "keymaster.ico"),
    version=str(project_root / "installer" / "version_info.txt"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="KeyMaster",
)
