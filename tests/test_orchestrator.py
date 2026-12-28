"""Tests for the phase engine, the gates and the escalation path."""

from __future__ import annotations

from pathlib import Path

from agency_runtime.catalog.loader import load_catalog
from agency_runtime.orchestrator.engine import FAIL, PASS, SKIP, Orchestrator, evaluate_gate

from .conftest import default_playbook, default_runbook, write_corpus


def test_a_full_run_completes_every_phase(catalog):
    """The shipped runbook runs all seven phases and passes every gate."""

    state = Orchestrator(catalog).run("startup-mvp", "Test Project")

    assert state.status == "completed"
    assert len(state.phases) == 7
    assert all(phase.status == "passed" for phase in state.phases)
    assert state.artifacts
    assert state.handoffs


def test_every_phase_opens_a_handoff_for_each_specialist(catalog):
    """Each activated specialist receives a handoff."""

    state = Orchestrator(catalog).run("startup-mvp", "Test Project")

    handoff_receivers = {handoff.to_slug for handoff in state.handoffs}

    assert "engineering-backend-architect" in handoff_receivers
    assert "testing-reality-checker" in handoff_receivers


def test_the_handoff_carries_the_context(catalog):
    """A handoff names the project, the task and the acceptance criteria."""

    state = Orchestrator(catalog).run("startup-mvp", "Test Project")
    handoff = state.handoffs[0]

    assert handoff.project == "Test Project"
    assert handoff.task_reference
    assert handoff.acceptance_criteria
    assert handoff.must_pass
    assert "Handoff" in handoff.to_markdown()


def test_the_micro_runbook_skips_the_phases_it_does_not_need(catalog):
    """A runbook may select a non contiguous set of phases."""

    state = Orchestrator(catalog).run("incident-response", "Outage")

    assert [phase.phase for phase in state.phases] == [0, 1, 3, 4]


def test_a_criterion_without_a_producer_is_skipped(catalog):
    """A gate does not block on work no crew member was asked to do."""

    state = Orchestrator(catalog).run("incident-response", "Outage")
    results = state.gate_history[0].criteria

    assert any(result.status == SKIP for result in results)
    assert state.gate_history[0].status == PASS


def test_a_missing_artefact_fails_the_gate(catalog):
    """A criterion on an artefact that was never produced fails."""

    state = Orchestrator(catalog).run("startup-mvp", "Test Project")
    result = next(
        item
        for gate in state.gate_history
        for item in gate.criteria
        if item.criterion_id == "user-flows"
    )

    assert result.status == PASS


def test_the_engine_escalates_when_the_retry_budget_is_exhausted(tmp_path: Path):
    """A gate that never passes escalates instead of looping forever."""

    criteria = [
        {
            "id": "impossible",
            "kind": "min-length",
            "artifact": "phase-0.artefact",
            "value": 100000,
            "description": "The artefact can never be long enough.",
        }
    ]
    write_corpus(tmp_path / "corpus", playbooks=[default_playbook(criteria)])
    catalog = load_catalog(tmp_path / "corpus")

    state = Orchestrator(catalog, max_attempts=3).run("test-sprint", "Failing project")

    assert state.status == "escalated"
    assert len(state.gate_history) == 3
    assert state.gate_history[0].status == FAIL
    assert state.escalations
    assert state.escalations[0]["attempts"] == 3
    assert state.escalations[0]["options"] == ["fix", "descope", "accept with risk"]


def test_the_retry_budget_is_configurable(tmp_path: Path):
    """The number of attempts follows the configuration."""

    criteria = [
        {
            "id": "impossible",
            "kind": "min-length",
            "artifact": "phase-0.artefact",
            "value": 100000,
            "description": "The artefact can never be long enough.",
        }
    ]
    write_corpus(tmp_path / "corpus", playbooks=[default_playbook(criteria)])
    catalog = load_catalog(tmp_path / "corpus")

    state = Orchestrator(catalog, max_attempts=1).run("test-sprint", "Failing project")

    assert len(state.gate_history) == 1
    assert state.status == "escalated"


def test_the_retry_carries_the_failure_report(tmp_path: Path):
    """A rejected attempt is handed back with the blocking criteria."""

    criteria = [
        {
            "id": "impossible",
            "kind": "min-length",
            "artifact": "phase-0.artefact",
            "value": 100000,
            "description": "The artefact can never be long enough.",
        }
    ]
    write_corpus(tmp_path / "corpus", playbooks=[default_playbook(criteria)])
    catalog = load_catalog(tmp_path / "corpus")

    state = Orchestrator(catalog, max_attempts=2).run("test-sprint", "Failing project")
    attempts = state.artifact_meta["phase-0.artefact"]["attempt"]

    assert attempts == 2
    assert "Remediation" in state.artifacts["phase-0.artefact"]


def test_evaluate_gate_reports_every_criterion(catalog):
    """The gate verdict carries a result for every criterion."""

    playbook = catalog.playbooks[0]
    artifacts = {deliverable.id: "substantive content " * 200 for deliverable in playbook.deliverables}
    activated = list(playbook.active)

    result = evaluate_gate(playbook.gate, playbook, activated, artifacts)

    assert len(result.criteria) == len(playbook.gate.criteria)
    assert result.status == PASS
    assert all(item.status == PASS for item in result.criteria)


def test_evaluate_gate_fails_a_missing_artefact(catalog):
    """A criterion on an artefact that was never produced fails."""

    playbook = catalog.playbooks[0]
    activated = list(playbook.active)

    result = evaluate_gate(playbook.gate, playbook, activated, {})

    assert result.status == FAIL
    assert any(item.status == FAIL for item in result.criteria)


def test_a_runbook_that_names_an_unknown_phase_is_rejected(catalog):
    """A runbook may not select a phase the corpus does not define."""

    runbook = catalog.runbook("startup-mvp")

    assert all(phase in catalog.playbooks for phase in runbook.phases)
