"""Allow the runtime to be started with python -m agency_runtime."""

from __future__ import annotations

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
