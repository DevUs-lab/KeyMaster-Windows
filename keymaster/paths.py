from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def bundle_root() -> Path:
    """Directory containing the application resources.

    PyInstaller extracts bundled files into ``sys._MEIPASS``.  In a source
    checkout the package lives one directory below the project root.
    """
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


APP_DIR = Path(__file__).resolve().parent
ASSETS_DIR = APP_DIR / "assets"
COURSES_DIR = ASSETS_DIR / "courses"
LAYOUTS_DIR = ASSETS_DIR / "keyboardlayouts"
SOUNDS_DIR = ASSETS_DIR / "sounds"
LOGO_FILE = ASSETS_DIR / "keymaster-logo.png"
ICON_FILE = ASSETS_DIR / "keymaster.ico"


def _migrate_legacy_data(root: Path, legacy: Path) -> None:
    """Copy a pre-KeyMaster data folder on first launch.

    Existing KTouch Replica installations keep their profiles and custom
    lessons.  The legacy folder is left untouched; KeyMaster works on its own
    copy from then on.
    """
    if root.exists() or not legacy.is_dir():
        return
    try:
        shutil.copytree(legacy, root)
    except Exception:
        # If copying fails, still create a usable data directory.
        root.mkdir(parents=True, exist_ok=True)


def user_data_dir() -> Path:
    """Return the per-user writable data directory (created on demand)."""
    override = os.environ.get("KEYMASTER_HOME") or os.environ.get(
        "KTOUCH_REPLICA_HOME"
    )
    if override:
        root = Path(override).expanduser()
    elif sys.platform == "win32":
        appdata = Path(
            os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")
        )
        root = appdata / "KeyMaster"
        _migrate_legacy_data(root, appdata / "KTouchReplica")
    else:
        data_home = Path(
            os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")
        )
        root = data_home / "keymaster"
        _migrate_legacy_data(root, data_home / "ktouch-replica")
    root.mkdir(parents=True, exist_ok=True)
    return root


def custom_courses_dir() -> Path:
    path = user_data_dir() / "custom" / "courses"
    path.mkdir(parents=True, exist_ok=True)
    return path


def custom_layouts_dir() -> Path:
    path = user_data_dir() / "custom" / "keyboardlayouts"
    path.mkdir(parents=True, exist_ok=True)
    return path


def exports_dir() -> Path:
    path = user_data_dir() / "exports"
    path.mkdir(parents=True, exist_ok=True)
    return path
