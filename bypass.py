#!/usr/bin/env python3
"""Standalone entry point: run `python bypass.py` with no installation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from phoenix_expiry_bypass.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
