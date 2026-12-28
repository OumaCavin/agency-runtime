"""Tests for the deliverable package."""

from __future__ import annotations

import json
from pathlib import Path

from agency_runtime.deliverables.pipeline import write_package
from agency_runtime.orchestrator.engine import Orchestrator


def test_the_package_contains_every_expected_document(catalog, tmp_path: Path):
    """A run writes the brief, the gate report, the trace and the state."""

    state = Orchestrator(catalog).run("startup-mvp", "Test Project")
    package = write_package(state, tmp_path / "package")

    assert package.directory.exists()
    for name in ("project-brief.md", "quality-gates.md", "trace.md", "run.json", "manifest.md"):
        assert (package.directory / name).exists()


def test_every_artefact_is_written(catalog, tmp_path: Path):
    """Each artefact produced by the run is written out."""

    state = Orchestrator(catalog).run("startup-mvp", "Test Project")
    package = write_package(state, tmp_path / "package")

    artifact_files = [name for name in package.files if name.startswith("artifacts/")]

    assert len(artifact_files) == len(state.artifacts)


def test_every_handoff_is_written(catalog, tmp_path: Path):
    """Each handoff is written out as a readable document."""

    state = Orchestrator(catalog).run("startup-mvp", "Test Project")
    package = write_package(state, tmp_path / "package")

    handoff_files = [name for name in package.files if name.startswith("handoffs/")]

    assert len(handoff_files) == len(state.handoffs)
    content = (package.directory / handoff_files[0]).read_text(encoding="utf-8")
    assert "## Deliverable Request" in content


def test_the_run_state_is_machine_readable(catalog, tmp_path: Path):
    """The run state is valid JSON."""

    state = Orchestrator(catalog).run("startup-mvp", "Test Project")
    package = write_package(state, tmp_path / "package")

    payload = json.loads((package.directory / "run.json").read_text(encoding="utf-8"))

    assert payload["status"] == "completed"
    assert payload["runbook"] == "startup-mvp"
    assert len(payload["phases"]) == 7


def test_the_brief_reports_the_run(catalog, tmp_path: Path):
    """The brief states the status, the crew and the gate results."""

    state = Orchestrator(catalog).run("startup-mvp", "Test Project")
    package = write_package(state, tmp_path / "package")
    brief = (package.directory / "project-brief.md").read_text(encoding="utf-8")

    assert "Project Brief: Test Project" in brief
    assert "| **Status** | completed |" in brief
    assert "## Decision" in brief
    assert "Discovery Gate" in brief


def test_the_gate_report_lists_every_criterion(catalog, tmp_path: Path):
    """The gate report shows each criterion and its result."""

    state = Orchestrator(catalog).run("startup-mvp", "Test Project")
    package = write_package(state, tmp_path / "package")
    report = (package.directory / "quality-gates.md").read_text(encoding="utf-8")

    assert "Discovery Gate" in report
    assert "PASS" in report
    assert "| Criterion | Kind | Result | Detail |" in report
