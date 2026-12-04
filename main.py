"""Start KeyMaster from a source checkout.

``python main.py`` runs the application in a console window.
On Windows, double-click ``KeyMaster.pyw`` for the same application without a
console window.
"""

from __future__ import annotations

import sys

from keymaster.app import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
