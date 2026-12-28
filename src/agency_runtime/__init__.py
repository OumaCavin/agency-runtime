"""Agency Runtime - execute a roster of AI specialists as a coordinated delivery pipeline.

The runtime reads a corpus of agent definitions, assembles a crew from a
runbook roster, drives the seven phase pipeline with quality gates and
handoffs between specialists, and emits the resulting deliverables.
"""

from __future__ import annotations

__version__ = "1.0.0"
__all__ = ["__version__"]
