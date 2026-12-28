#!/usr/bin/env python3
"""Run the pipeline end to end and summarise what it produced.

This is the demonstration script. It validates the corpus, assembles the
crew, runs every phase of the selected runbook, writes the package and prints
a summary of the run.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from agency_runtime.catalog.loader import load_catalog  # noqa: E402
from agency_runtime.deliverables.pipeline import write_package  # noqa: E402
from agency_runtime.orchestrator.engine import Orchestrator  # noqa: E402
from agency_runtime.team.builder import build_team  # noqa: E402


def main() -> int:
    """Run the demonstration."""

    parser = argparse.ArgumentParser(description="Run the agency pipeline as a demonstration.")
    parser.add_argument("--runbook", default="startup-mvp")
    parser.add_argument("--project", default="Agency Runtime Demonstration")
    parser.add_argument("--out", default=str(REPO_ROOT / ".agency-runtime" / "demo"))
    args = parser.parse_args()

    catalog = load_catalog(REPO_ROOT / "corpus")
    runbook = catalog.runbook(args.runbook)
    team = build_team(runbook, catalog.agents)

    print()
    print(f"  Runbook    : {runbook.title} ({runbook.mode}, {runbook.duration})")
    print(f"  Phases     : {', '.join(str(phase) for phase in runbook.phases)}")
    print(f"  Crew       : {len(team.members)} specialist(s)")
    for group in runbook.roster:
        print(f"               {group.group:<16} {len(group.agents):>2} member(s), {group.kind}")
    print()

    state = Orchestrator(catalog).run(runbook.slug, args.project)
    package = write_package(state, Path(args.out))

    print()
    print(f"  Status     : {state.status}")
    print(f"  Artefacts  : {len(state.artifacts)}")
    print(f"  Handoffs   : {len(state.handoffs)}")
    passed = sum(1 for gate in state.gate_history if gate.status == "pass")
    failed = sum(1 for gate in state.gate_history if gate.status == "fail")
    print(f"  Gates      : {passed} passed, {failed} failed")
    print()
    for phase in state.phases:
        gate = phase.gates[-1] if phase.gates else None
        verdict = gate.status if gate else "not evaluated"
        print(f"  Phase {phase.phase} {phase.name:<32} {phase.status:<10} gate {verdict}")
    print()
    print(f"  Package    : {package.directory}")
    print(f"  Brief      : {package.directory / 'project-brief.md'}")
    print(f"  Gate report: {package.directory / 'quality-gates.md'}")
    print(f"  Trace      : {package.directory / 'trace.md'}")
    print()

    return 0 if state.status == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
