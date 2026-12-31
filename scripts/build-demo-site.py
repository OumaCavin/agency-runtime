#!/usr/bin/env python3
"""Build the static demo site from a real run of the pipeline.

The static site carries the same interface as the live dashboard, but it
reads its data from a baked JSON document instead of the API. That makes it
load instantly, work without a Python process, and stay identical to the
live application because both read the same code.

The build also publishes the screenshot gallery, so the recorded evidence of
the working interface travels with the deployment it documents.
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
SCREENSHOTS_DIR = REPO_ROOT / "docs" / "screenshots"

GALLERY_CAPTIONS = {
    "01-dashboard": "The dashboard at rest: the roster, the scenarios and the run history.",
    "02-roster-filter": "Filtering the roster by division and by free text.",
    "03-scenario-crew": "The crew a delivery scenario assembles, with its activation rules.",
    "04-phase-plan": "The phase plan, the gate that closes each phase and the crew it calls.",
    "05-pipeline-run": "A finished run: the status, the summary and the phase timeline.",
    "06-pipeline-run-full": "The same run from the top of the summary to the handoff log.",
    "07-artefact-viewer": "An artefact opened in the inspector, rendered as Markdown.",
    "08-handoff-viewer": "A handoff document with its acceptance criteria.",
    "09-shortcuts": "The keyboard shortcuts of the dashboard.",
    "10-search-empty": "An empty search result, with the reason and the way out.",
    "11-mobile": "The dashboard on a phone-sized viewport.",
    "12-api": "The JSON API the dashboard reads.",
    "13-static-demo": "The static build of the same interface, served without Python.",
    "14-gallery": "The gallery of the working application.",
}

GALLERY_TEMPLATE = """<!DOCTYPE html>
<html lang="en" data-mode="static">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Screenshots of the Agency Runtime dashboard, the pipeline run, the artefact viewer and the JSON API.">
<meta name="color-scheme" content="dark">
<title>Agency Runtime - screenshot gallery</title>
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/styles.css">
<style>
.gallery { max-width: 1180px; margin: 0 auto; padding: 40px 24px 72px; }
.gallery-head { display: flex; align-items: baseline; justify-content: space-between; gap: 20px; flex-wrap: wrap; margin-bottom: 6px; }
.gallery-head h1 { margin: 0; font-size: 26px; letter-spacing: -0.01em; }
.gallery-head p { margin: 0; color: var(--muted); font-size: 13px; }
.gallery-back { color: var(--accent); text-decoration: none; font-size: 13px; }
.gallery-back:hover { text-decoration: underline; }
.gallery-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 20px; margin-top: 26px; }
.shot { margin: 0; background: var(--panel); border: 1px solid var(--line-soft); border-radius: var(--radius); overflow: hidden; }
.shot img { display: block; width: 100%; height: auto; background: var(--bg); }
.shot figcaption { padding: 12px 14px; color: var(--text-2); font-size: 12.5px; border-top: 1px solid var(--line-soft); }
</style>
</head>
<body>
<main class="gallery">
  <div class="gallery-head">
    <div>
      <h1>Screenshot gallery</h1>
      <p>COUNT screens captured from the running application.</p>
    </div>
    <a class="gallery-back" href="index.html">Back to the dashboard</a>
  </div>
  <div class="gallery-grid">
CARDS
  </div>
</main>
</body>
</html>
"""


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
        # The mission and the rules are baked as well, so the static roster
        # answers a search exactly like the live API does.
        "agents": [
            dict(
                agent.to_dict(),
                mission=agent.mission,
                rules=agent.rules,
            )
            for agent in catalog.agent_list()
        ],
        "runbooks": runbooks,
        "runs": [state.to_dict()],
        "run": run_payload,
    }


def write_gallery(output_dir: Path, screenshots_dir: Path) -> List[str]:
    """Copy the screenshots into the site and write the gallery page."""

    if not screenshots_dir.is_dir():
        return []

    target = output_dir / "screenshots"
    target.mkdir(parents=True, exist_ok=True)

    written: List[str] = []
    cards: List[str] = []
    for image in sorted(screenshots_dir.glob("*.png")):
        shutil.copy2(image, target / image.name)
        written.append(f"screenshots/{image.name}")
        stem = image.stem
        caption = GALLERY_CAPTIONS.get(stem, stem.replace("-", " "))
        cards.append(
            "      <figure class=\"shot\">\n"
            f"        <img src=\"screenshots/{image.name}\" alt=\"{caption}\" loading=\"lazy\">\n"
            f"        <figcaption>{caption}</figcaption>\n"
            "      </figure>"
        )

    page = GALLERY_TEMPLATE.replace("CARDS", "\n".join(cards)).replace("COUNT", str(len(cards)))
    (output_dir / "gallery.html").write_text(page, encoding="utf-8")
    written.append("gallery.html")
    return written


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
    index = index.replace('href="/gallery.html"', 'href="gallery.html"')
    (output_dir / "index.html").write_text(index, encoding="utf-8")

    (output_dir / "data" / "site.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    write_gallery(output_dir, SCREENSHOTS_DIR)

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
