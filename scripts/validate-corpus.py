#!/usr/bin/env python3
"""Validate the corpus and the repository metadata.

The check fails the build when the corpus is incoherent or when a file does
not carry the authorship metadata the project requires.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from agency_runtime.catalog.loader import load_catalog  # noqa: E402
from agency_runtime.errors import AgencyError  # noqa: E402

REQUIRED_AUTHOR = "Cavin Otieno"
EXPECTED_CORPUS = 18
EXPECTED_DIVISIONS = 8
EXPECTED_PLAYBOOKS = 7
EXPECTED_RUNBOOKS = 3


def main() -> int:
    """Validate the corpus and report the result."""

    problems = []

    try:
        catalog = load_catalog(REPO_ROOT / "corpus")
    except AgencyError as error:
        print(f"Corpus is invalid: {error}", file=sys.stderr)
        return 1

    if len(catalog.agents) != EXPECTED_CORPUS:
        problems.append(f"expected {EXPECTED_CORPUS} specialists, found {len(catalog.agents)}")
    if len(catalog.divisions) != EXPECTED_DIVISIONS:
        problems.append(f"expected {EXPECTED_DIVISIONS} divisions, found {len(catalog.divisions)}")
    if len(catalog.playbooks) != EXPECTED_PLAYBOOKS:
        problems.append(f"expected {EXPECTED_PLAYBOOKS} playbooks, found {len(catalog.playbooks)}")
    if len(catalog.runbooks) != EXPECTED_RUNBOOKS:
        problems.append(f"expected {EXPECTED_RUNBOOKS} runbooks, found {len(catalog.runbooks)}")

    for agent in catalog.agent_list():
        if not agent.author.startswith(REQUIRED_AUTHOR):
            problems.append(f"{agent.slug}: the author is not {REQUIRED_AUTHOR}")
        if not agent.mission:
            problems.append(f"{agent.slug}: the definition has no core mission")
        if not agent.rules:
            problems.append(f"{agent.slug}: the definition has no critical rules")
        if not agent.deliverables:
            problems.append(f"{agent.slug}: the definition declares no deliverables")

    for runbook in catalog.runbooks:
        if not runbook.roster:
            problems.append(f"runbook {runbook.slug} has an empty roster")
        if not runbook.phases:
            problems.append(f"runbook {runbook.slug} selects no phase")

    if problems:
        print("Corpus validation failed:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    print("Corpus is valid.")
    print(f"  specialists : {len(catalog.agents)}")
    print(f"  divisions   : {len(catalog.divisions)}")
    print(f"  playbooks   : {len(catalog.playbooks)}")
    print(f"  runbooks    : {len(catalog.runbooks)}")
    print("  authorship  : every definition is attributed to " + REQUIRED_AUTHOR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
