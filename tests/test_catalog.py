"""Tests for the catalogue loader."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agency_runtime.catalog.loader import load_catalog
from agency_runtime.errors import CorpusError, PlaybookError, RunbookError

from .conftest import default_playbook, default_runbook, write_corpus


def test_loads_the_shipped_corpus(catalog):
    """The shipped corpus loads and reports what it holds."""

    assert len(catalog.agents) == 18
    assert len(catalog.divisions) == 8
    assert len(catalog.playbooks) == 7
    assert len(catalog.runbooks) == 3


def test_every_agent_declares_the_required_fields(catalog):
    """Every specialist carries the identity fields the runtime depends on."""

    for agent in catalog.agent_list():
        assert agent.name
        assert agent.description
        assert agent.color.startswith("#")
        assert agent.emoji
        assert agent.vibe
        assert agent.author.startswith("Cavin Otieno")


def test_agent_sections_are_parsed(catalog):
    """The mission, rules and deliverables are read from the body."""

    agent = catalog.agent("engineering-backend-architect")

    assert agent.mission
    assert agent.rules
    assert agent.deliverables
    assert any("idempotent" in rule.lower() for rule in agent.rules)


def test_divisions_agree_with_the_agent_files(catalog):
    """Every agent sits in the division it declares."""

    for division in catalog.division_list():
        for agent in division.agents:
            assert agent.division == division.key


def test_search_matches_the_description(catalog):
    """A free text search finds specialists by description."""

    matches = catalog.search("idempotent")

    assert any(agent.slug == "engineering-backend-architect" for agent in matches)


def test_search_with_an_empty_query_returns_everything(catalog):
    """An empty query does not filter the roster."""

    assert len(catalog.search("")) == len(catalog.agents)


def test_runbook_rosters_resolve_to_real_agents(catalog):
    """Every roster entry points at a specialist that exists."""

    for runbook in catalog.runbooks:
        for group in runbook.roster:
            for slug in group.agents:
                assert slug in catalog.agents


def test_playbook_deliverables_have_a_producer(catalog):
    """Every declared artefact names the specialist that owns it."""

    for playbook in catalog.playbooks.values():
        for deliverable in playbook.deliverables:
            assert playbook.producer_of(deliverable.id) == deliverable.agent


def test_rejects_an_unknown_agent_in_a_roster(tmp_path: Path):
    """A roster that names a missing specialist is rejected at load time."""

    runbook = default_runbook()
    runbook["roster"][0]["agents"].append("ghost")
    write_corpus(tmp_path / "corpus", runbooks=[runbook])

    with pytest.raises(RunbookError):
        load_catalog(tmp_path / "corpus")


def test_rejects_an_unknown_agent_in_a_playbook(tmp_path: Path):
    """A playbook that names a missing specialist is rejected at load time."""

    playbook = default_playbook()
    playbook["active"].append("ghost")
    write_corpus(tmp_path / "corpus", playbooks=[playbook])

    with pytest.raises(PlaybookError):
        load_catalog(tmp_path / "corpus")


def test_rejects_a_criterion_on_an_undeclared_artefact(tmp_path: Path):
    """A gate criterion must point at an artefact the phase declares."""

    playbook = default_playbook()
    playbook["gate"]["criteria"].append(
        {
            "id": "ghost",
            "kind": "artifact",
            "artifact": "phase-0.ghost",
            "description": "An artefact nobody produces.",
        }
    )
    write_corpus(tmp_path / "corpus", playbooks=[playbook])

    with pytest.raises(PlaybookError):
        load_catalog(tmp_path / "corpus")


def test_rejects_a_missing_corpus(tmp_path: Path):
    """A corpus directory without agents is rejected."""

    (tmp_path / "empty").mkdir()

    with pytest.raises(CorpusError):
        load_catalog(tmp_path / "empty")


def test_rejects_an_invalid_divisions_file(tmp_path: Path):
    """A divisions file without a divisions map is rejected."""

    root = write_corpus(tmp_path / "corpus")
    (root / "divisions.json").write_text(json.dumps({"other": {}}), encoding="utf-8")

    with pytest.raises(CorpusError):
        load_catalog(root)
