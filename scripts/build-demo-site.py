#!/usr/bin/env python3
"""Build the static demo site from a real run of the pipeline.

The static site carries the same interface as the live dashboard, but it
reads its data from a baked JSON document instead of the API. That makes it
load instantly, work without a Python process, and stay identical to the
live application because both read the same code.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Dict, List

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from agency_runtime.catalog.loader import load_catalog  # noqa: E402
from agency_runtime.orchestrator.engine import Orchestrator  # noqa: E402
from agency_runtime.team.builder import build_team  # noqa: E402

STATIC_DIR = REPO_ROOT / "src" / "agency_runtime" / "server" / "static"


def build_payload(catalog, runbook_slug: str, project: str) -> Dict[str, object]:
    """Run the pipeline and collect everything the static site needs."""

    runbook = catalog.runbook(runbook_slug)
    team = build_team(runbook, catalog.agents)

    runbooks: List[Dict[str, object]] = []
    for item in catalog.runbooks:
        payload = item.to_dict()
        item_team = build_team(item, catalog.agents)
        payload["team"] = item_team.to_dict()
        payload["plan"] = [
            {
                "phase": phase,
                "name": catalog.playbooks[phase].name,
                "gate": catalog.playbooks[phase].gate.name,
                "crew": [member.agent.name for member in item_team.members_for_phase(phase, catalog.playbooks[phase])],
            }
            for phase in item.phases
            if phase in catalog.playbooks
        ]
        runbooks.append(payload)

    state = Orchestrator(catalog).run(runbook_slug, project)
    run_payload = state.to_dict()
    run_payload["artifacts_content"] = dict(state.artifacts)

    return {
        "stats": catalog.stats(),
        "divisions": [division.to_dict() for division in catalog.division_list()],
        "agents": [agent.to_dict() for agent in catalog.agent_list()],
        "runbooks": runbooks,
        "runs": [state.to_dict()],
        "run": run_payload,
    }


def write_site(payload: Dict[str, object], output_dir: Path) -> List[str]:
    """Write the static site and return the files it contains."""

    if output_dir.exists():
        shutil.rmtree(output_dir)
    (output_dir / "assets").mkdir(parents=True, exist_ok=True)
    (output_dir / "data").mkdir(parents=True, exist_ok=True)

    for name in ("styles.css", "app.js", "markdown.js", "favicon.svg"):
        shutil.copy2(STATIC_DIR / name, output_dir / "assets" / name)

    index = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    index = index.replace('data-mode="live"', 'data-mode="static"')
    index = index.replace('href="/static/', 'href="assets/')
    index = index.replace('src="/static/', 'src="assets/')
    index = index.replace('href="/static/favicon.svg"', 'href="assets/favicon.svg"')
    (output_dir / "index.html").write_text(index, encoding="utf-8")

    (output_dir / "data" / "site.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    return sorted(str(path.relative_to(output_dir)) for path in output_dir.rglob("*") if path.is_file())


def main() -> int:
    """Build the static demo site."""

    parser = argparse.ArgumentParser(description="Build the static demo site.")
    parser.add_argument("--runbook", default="startup-mvp")
    parser.add_argument("--project", default="Agency Runtime Demonstration")
    parser.add_argument("--out", default=str(REPO_ROOT / "site"))
    args = parser.parse_args()

    catalog = load_catalog(REPO_ROOT / "corpus")
    payload = build_payload(catalog, args.runbook, args.project)
    files = write_site(payload, Path(args.out))

    print(f"Static demo site written to {args.out}")
    print(f"  files      : {len(files)}")
    print(f"  artefacts  : {len(payload['run']['artifacts'])}")
    print(f"  crew       : {len(payload['run']['team'])}")
    for name in files:
        print(f"  - {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
