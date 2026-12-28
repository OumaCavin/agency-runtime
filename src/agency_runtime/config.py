"""Runtime configuration and corpus discovery."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent.parent
DEFAULT_CORPUS_DIR = PROJECT_ROOT / "corpus"
DEFAULT_RUNS_DIR = PROJECT_ROOT / ".agency-runtime" / "runs"


def _env_path(name: str, fallback: Path) -> Path:
    """Resolve a path from the environment, falling back to a default."""

    raw = os.environ.get(name)
    return Path(raw).expanduser().resolve() if raw else fallback


@dataclass(frozen=True)
class Settings:
    """Resolved paths and runtime options.

    The corpus directory holds the agent definitions, the division catalogue,
    the phase playbooks and the runbook rosters. The runs directory is where
    finished runs are written.
    """

    corpus_dir: Path = DEFAULT_CORPUS_DIR
    runs_dir: Path = DEFAULT_RUNS_DIR
    provider: str = "deterministic"
    model: str = "offline"

    @classmethod
    def from_env(cls) -> "Settings":
        """Build settings from the environment, falling back to the defaults."""

        return cls(
            corpus_dir=_env_path("AGENCY_CORPUS_DIR", DEFAULT_CORPUS_DIR),
            runs_dir=_env_path("AGENCY_RUNS_DIR", DEFAULT_RUNS_DIR),
            provider=os.environ.get("AGENCY_PROVIDER", "deterministic"),
            model=os.environ.get("AGENCY_MODEL", "offline"),
        )
