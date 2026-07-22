"""Entry point for ``python -m callsmith``."""

from __future__ import annotations

import sys

from callsmith.cli import main

if __name__ == "__main__":
    sys.exit(main())
