"""Build a complete corresponding-source archive for KeyMaster.

The archive is placed next to the application build and is also copied into
the Windows installer.  It contains every file needed to rebuild the
distributed application, including the icons, tests, build scripts and
installer definition.

Usage:
    python tools/make_source_bundle.py
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from keymaster import __version__  # noqa: E402

OUT_DIR = ROOT / "dist"
OUTPUT = OUT_DIR / f"KeyMaster-{__version__}-source.zip"

STANDALONE_FILES = [
    ".gitignore",
    "CHANGELOG.md",
    "COPYING",
    "KeyMaster.pyw",
    "KeyMaster.spec",
    "KTouch.pyw",
    "KTouch.spec",
    "LICENSE",
    "Launch KeyMaster.bat",
    "Launch KTouch.bat",
    "README.md",
    "THIRD-PARTY-NOTICES.md",
    "build_installer.ps1",
    "build_windows.ps1",
    "main.py",
    "requirements.txt",
]

SOURCE_DIRECTORIES = [
    "branding",
    "docs",
    "installer",
    "keymaster",
    "licenses",
    "tests",
    "tools",
]

EXCLUDED_PARTS = {
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".venv",
    "build",
    "dist",
    "ktouch-v25.12.0",
}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".log", ".zip", ".tar.gz"}


LEGACY_ARTWORK = {
    Path("keymaster/assets/ktouch-logo.png"),
    Path("keymaster/assets/ktouch.ico"),
}


def included(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    if relative in LEGACY_ARTWORK:
        # Kept in the working tree for historical reference, but KeyMaster
        # does not use or redistribute the KDE artwork in release archives.
        return False
    if any(part in EXCLUDED_PARTS for part in relative.parts):
        return False
    if path.name == "ktouch-v25.12.0.tar.gz":
        return False
    if path.suffix in EXCLUDED_SUFFIXES or path.name.endswith(".tar.gz"):
        return False
    return path.is_file()


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files: list[Path] = []
    for name in STANDALONE_FILES:
        path = ROOT / name
        if path.is_file():
            files.append(path)
        else:
            print(f"warning: missing expected file {name}", file=sys.stderr)

    for directory in SOURCE_DIRECTORIES:
        base = ROOT / directory
        if not base.is_dir():
            continue
        files.extend(
            sorted(path for path in base.rglob("*") if included(path))
        )

    with zipfile.ZipFile(
        OUTPUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for path in sorted(set(files)):
            archive.write(path, path.relative_to(ROOT).as_posix())

    total = sum(path.stat().st_size for path in set(files))
    print(f"source files: {len(set(files))}")
    print(f"uncompressed: {total / (1024 * 1024):.1f} MB")
    print(f"archive: {OUTPUT} ({OUTPUT.stat().st_size / (1024 * 1024):.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
