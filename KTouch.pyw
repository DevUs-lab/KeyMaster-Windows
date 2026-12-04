"""Legacy launcher: start KeyMaster without a console window (Windows).

Double-click this file, or run ``pythonw KTouch.pyw``.  New installations
should use ``KeyMaster.pyw`` instead.
"""

from __future__ import annotations

import sys

from keymaster.app import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
