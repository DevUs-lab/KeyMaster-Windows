# -*- mode: python ; coding: utf-8 -*-
"""Legacy build filename retained for existing scripts.

KeyMaster.spec is the canonical PyInstaller definition. This file executes the
same specification so old build commands continue to produce KeyMaster.
"""

from pathlib import Path

exec(
    compile(
        (Path(SPECPATH) / "KeyMaster.spec").read_text(encoding="utf-8"),
        "KeyMaster.spec",
        "exec",
    )
)
