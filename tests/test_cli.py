"""Tests for the command line interface."""

from __future__ import annotations

from pathlib import Path

from agency_runtime.cli import main


def test_validate_reports_a_valid_corpus(capsys):
    """The validate command confirms the corpus."""

    assert main(["validate"]) == 0
    assert "corpus is valid" in capsys.readouterr().out


def test_validate_reports_an_invalid_corpus(capsys, tmp_path: Path):
    """The validate command fails loudly on a broken corpus."""

    assert main(["--corpus", str(tmp_path), "validate"]) == 1
    assert "Corpus is invalid" in capsys.readouterr().err


def test_catalog_list_prints_the_roster(capsys):
    """The catalog command lists the specialists."""

    assert main(["catalog", "list"]) == 0
    output = capsys.readouterr().out

    assert "Backend Architect" in output
    assert "18 specialist(s)" in output


def test_catalog_list_can_filter_by_division(capsys):
    """The catalog command filters by division."""

    assert main(["catalog", "list", "--division", "testing"]) == 0
    output = capsys.readouterr().out

    assert "Reality Checker" in output
    assert "Backend Architect" not in output


def test_catalog_show_prints_one_definition(capsys):
    """The catalog command shows the detail of one specialist."""

    assert main(["catalog", "show", "testing-reality-checker"]) == 0
    output = capsys.readouterr().out

    assert "Reality Checker" in output
    assert "Critical rules" in output


def test_catalog_show_fails_on_an_unknown_slug(capsys):
    """An unknown slug is reported as an error."""

    assert main(["catalog", "show", "nobody"]) == 2
    assert "unknown agent slug" in capsys.readouterr().err


def test_team_build_shows_the_crew(capsys):
    """The team command assembles the crew of a runbook."""

    assert main(["team", "build", "startup-mvp"]) == 0
    output = capsys.readouterr().out

    assert "Core Team" in output
    assert "Phase plan" in output
    assert "Growth Team" in output


def test_team_build_fails_on_an_unknown_runbook(capsys):
    """An unknown runbook is reported as an error."""

    assert main(["team", "build", "nope"]) == 2
    assert "unknown runbook" in capsys.readouterr().err


def test_phases_lists_the_playbooks(capsys):
    """The phases command lists the pipeline stages."""

    assert main(["phases"]) == 0
    output = capsys.readouterr().out

    assert "Intelligence and Discovery" in output
    assert "Discovery Gate" in output


def test_run_executes_the_pipeline(capsys, tmp_path: Path):
    """The run command executes a pipeline and writes a package."""

    out = tmp_path / "package"
    assert main(["run", "startup-mvp", "--project", "CLI Project", "--out", str(out)]) == 0
    output = capsys.readouterr().out

    assert "run completed" in output
    assert (out / "project-brief.md").exists()
    assert (out / "run.json").exists()


def test_run_can_emit_json(capsys, tmp_path: Path):
    """The run command can emit a machine readable result."""

    out = tmp_path / "package"
    assert main(["--json", "run", "startup-mvp", "--project", "CLI Project", "--out", str(out)]) == 0
    output = capsys.readouterr().out

    assert '"status": "completed"' in output
    assert '"package"' in output
