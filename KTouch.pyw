"""Start KTouch without a console window (Windows).

Double-click this file, or run ``pythonw KTouch.pyw``.
"""

from __future__ import annotations

import sys

from ktouch_replica.app import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
