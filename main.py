#!/usr/bin/env python3
"""Shim so `python3 main.py` keeps working; prefer `ledgerbil` or `uv run ledgerbil`."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from ledgerbil.__main__ import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
