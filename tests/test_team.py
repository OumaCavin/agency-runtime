"""Tests for runbook roster resolution and activation rules."""

from __future__ import annotations

from agency_runtime.team.builder import Activation, build_team

from .conftest import default_playbook, default_runbook


def test_builds_the_crew_of_a_runbook(catalog):
    """A runbook roster becomes a crew of specialists."""

    runbook = catalog.runbook("startup-mvp")
    team = build_team(runbook, catalog.agents)

    assert len(team.members) == 18
    assert team.member("agents-orchestrator") is not None
    assert team.member("agents-orchestrator").group == "Core Team"


def test_the_core_team_is_always_activated(catalog):
    """The always group is permitted in every phase."""

    runbook = catalog.runbook("startup-mvp")
    team = build_team(runbook, catalog.agents)
    playbook = catalog.playbooks[0]

    active = team.members_for_phase(0, playbook)

    assert "agents-orchestrator" in [member.slug for member in active]


def test_the_growth_team_joins_at_its_phase(catalog):
    """A phase limited group cannot act before its phase."""

    runbook = catalog.runbook("startup-mvp")
    team = build_team(runbook, catalog.agents)

    early = team.members_for_phase(2, catalog.playbooks[2])
    late = team.members_for_phase(5, catalog.playbooks[5])

    assert "marketing-growth-hacker" not in [member.slug for member in early]
    assert "marketing-growth-hacker" in [member.slug for member in late]


def test_the_support_team_only_acts_on_demand(catalog):
    """An on demand member only acts where the playbook marks it optional."""

    runbook = catalog.runbook("startup-mvp")
    team = build_team(runbook, catalog.agents)

    phase_two = team.members_for_phase(2, catalog.playbooks[2])
    phase_six = team.members_for_phase(6, catalog.playbooks[6])

    assert "design-ui-designer" in [member.slug for member in phase_two]
    assert "design-ui-designer" not in [member.slug for member in phase_six]


def test_a_specialist_outside_the_playbook_does_not_act(catalog):
    """A crew member that the phase does not call on stays out."""

    runbook = catalog.runbook("startup-mvp")
    team = build_team(runbook, catalog.agents)
    phase_zero = team.members_for_phase(0, catalog.playbooks[0])

    assert "engineering-frontend-developer" not in [member.slug for member in phase_zero]


def test_activation_rules(tmp_path):
    """The three activation kinds behave as documented."""

    from agency_runtime.catalog.loader import load_catalog

    from .conftest import write_corpus

    playbook_data = default_playbook()
    playbook_data["on_demand"] = ["builder"]
    write_corpus(tmp_path / "corpus", playbooks=[playbook_data])
    playbook = load_catalog(tmp_path / "corpus").playbooks[0]

    always = Activation(kind="always")
    later = Activation(kind="phase", from_phase=3)
    on_demand = Activation(kind="on-demand")

    assert always.permits("builder", 0, playbook)
    assert not later.permits("builder", 2, playbook)
    assert later.permits("builder", 3, playbook)
    assert on_demand.permits("builder", 0, playbook)
    assert not on_demand.permits("checker", 0, playbook)


def test_the_team_serialises_to_json(catalog):
    """A team can be rendered for the API."""

    runbook = catalog.runbook("startup-mvp")
    team = build_team(runbook, catalog.agents)
    payload = team.to_dict()

    assert payload["runbook"] == "startup-mvp"
    assert payload["size"] == 18
    assert payload["members"][0]["slug"] == "agents-orchestrator"
