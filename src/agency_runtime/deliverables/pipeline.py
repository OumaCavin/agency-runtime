"""Write a finished run out as a reviewable package on disk."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from ..orchestrator.engine import RunState
from .renderers import render_brief, render_gate_report, render_manifest, render_trace


@dataclass(frozen=True)
class DeliverablePackage:
    """Where a run package was written and what it contains."""

    run_id: str
    directory: Path
    files: List[str]
    manifest: Dict[str, str]

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the package."""

        return {
            "run_id": self.run_id,
            "directory": str(self.directory),
            "files": list(self.files),
            "manifest": self.manifest,
        }


def _safe_name(value: str) -> str:
    """Turn an artefact id into a file name that is safe on every platform."""

    return value.replace("/", "-").replace(":", "-").strip()


def write_package(state: RunState, output_dir: Path) -> DeliverablePackage:
    """Write the full package for a run and return a description of it."""

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    manifest: Dict[str, str] = {}
    written: List[str] = []

    def write(relative: str, content: str, purpose: str) -> None:
        path = directory / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        manifest[relative] = purpose
        written.append(relative)

    write("project-brief.md", render_brief(state), "Executive brief of the run")
    write("quality-gates.md", render_gate_report(state), "Verdict of every quality gate")
    write("trace.md", render_trace(state), "Chronological execution trace")
    write(
        "run.json",
        json.dumps(state.to_dict(), indent=2, ensure_ascii=False) + "\n",
        "Machine readable run state",
    )

    for artifact_id in sorted(state.artifacts):
        meta = state.artifact_meta.get(artifact_id, {})
        relative = f"artifacts/{_safe_name(artifact_id)}.md"
        write(
            relative,
            state.artifacts[artifact_id],
            f"{meta.get('title', 'Artefact')} produced by {meta.get('agent_name', 'unknown')}",
        )

    for index, handoff in enumerate(state.handoffs, start=1):
        source = handoff.from_slug or handoff.from_agent
        target = handoff.to_slug or handoff.to_agent
        relative = f"handoffs/{index:03d}-{_safe_name(source)}-to-{_safe_name(target)}.md"
        write(relative, handoff.to_markdown(), f"Handoff for {handoff.task_reference}")

    write("manifest.md", render_manifest(state, manifest), "Index of the package")

    return DeliverablePackage(
        run_id=state.run_id,
        directory=directory,
        files=sorted(written),
        manifest=manifest,
    )
