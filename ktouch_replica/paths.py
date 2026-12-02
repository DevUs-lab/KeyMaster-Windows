from __future__ import annotations

import os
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
LOGO_FILE = ASSETS_DIR / "ktouch-logo.png"
ICON_FILE = ASSETS_DIR / "ktouch.ico"


def user_data_dir() -> Path:
    """Return the per-user writable data directory (created on demand)."""
    override = os.environ.get("KTOUCH_REPLICA_HOME")
    if override:
        root = Path(override).expanduser()
    elif sys.platform == "win32":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        root = root / "KTouchReplica"
    else:
        root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        root = root / "ktouch-replica"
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
