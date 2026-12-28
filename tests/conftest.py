"""Shared fixtures for the test suite."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

import pytest

from agency_runtime.catalog.loader import load_catalog
from agency_runtime.config import Settings

REPO_ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = REPO_ROOT / "corpus"

AGENT_TEMPLATE = """---
name: {name}
description: {description}
color: "#123456"
emoji: "E"
vibe: {vibe}
author: Cavin Otieno <cavin.otieno012@gmail.com>
division: {division}
---

# {name} Agent

You are **{name}**, the specialist for {description}.

## Your Identity and Memory

- **Role**: {description}
- **Personality**: Careful, specific, evidence driven

## Your Core Mission

1. Produce the {title}
2. Record the evidence for it

## Critical Rules

1. Do what was asked and nothing more
2. Every claim carries its evidence

## Deliverables

- {title} - the artefact this specialist owns
- evidence-log - the proof that supports it

## Communication Style

- Lead with the result
- Quote the number
"""


@pytest.fixture(scope="session")
def corpus_dir() -> Path:
    """Return the path of the shipped corpus."""

    return CORPUS_DIR


@pytest.fixture(scope="session")
def catalog():
    """Load the shipped corpus once for the whole session."""

    return load_catalog(CORPUS_DIR)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Return settings that write into a temporary directory."""

    return Settings(corpus_dir=CORPUS_DIR, runs_dir=tmp_path / "runs")


def write_agent(
    root: Path,
    division: str,
    slug: str,
    name: str,
    description: str = "A specialist used by the tests.",
    title: str = "Test Artefact",
) -> Path:
    """Write one agent definition into a corpus under construction."""

    directory = root / "agents" / division
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{slug}.md"
    path.write_text(
        AGENT_TEMPLATE.format(
            name=name,
            description=description,
            vibe="Keep the record honest.",
            division=division,
            title=title,
        ),
        encoding="utf-8",
    )
    return path


def write_corpus(
    root: Path,
    agents: Optional[List[dict]] = None,
    playbooks: Optional[List[dict]] = None,
    runbooks: Optional[List[dict]] = None,
    divisions: Optional[Dict[str, dict]] = None,
) -> Path:
    """Build a small but complete corpus for the failure scenarios."""

    root.mkdir(parents=True, exist_ok=True)

    catalog_divisions = divisions or {
        "engineering": {"label": "Engineering", "icon": "Code", "color": "#3B82F6"},
        "testing": {"label": "Testing", "icon": "FlaskConical", "color": "#F59E0B"},
    }
    (root / "divisions.json").write_text(
        json.dumps({"divisions": catalog_divisions}, indent=2), encoding="utf-8"
    )

    for agent in agents or [
        {"division": "engineering", "slug": "builder", "name": "Builder"},
        {"division": "testing", "slug": "checker", "name": "Checker"},
    ]:
        write_agent(
            root,
            agent["division"],
            agent["slug"],
            agent["name"],
            agent.get("description", "A specialist used by the tests."),
            agent.get("title", "Test Artefact"),
        )

    playbook_dir = root / "playbooks"
    playbook_dir.mkdir(parents=True, exist_ok=True)
    for playbook in playbooks or [default_playbook()]:
        (playbook_dir / f"phase-{playbook['phase']}-{playbook['slug']}.json").write_text(
            json.dumps(playbook, indent=2), encoding="utf-8"
        )

    (root / "runbooks.json").write_text(
        json.dumps({"runbooks": runbooks or [default_runbook()]}, indent=2), encoding="utf-8"
    )
    return root


def default_playbook(criteria: Optional[List[dict]] = None) -> dict:
    """Return a single phase playbook that passes with the default corpus."""

    return {
        "phase": 0,
        "slug": "build",
        "name": "Build",
        "objective": "Build the thing and prove it.",
        "active": ["builder", "checker"],
        "on_demand": [],
        "deliverables": [
            {"id": "phase-0.artefact", "agent": "builder", "title": "Test Artefact"},
            {"id": "phase-0.verdict", "agent": "checker", "title": "Test Verdict"},
        ],
        "gate": {
            "id": "build-gate",
            "name": "Build Gate",
            "keepers": ["checker"],
            "criteria": criteria
            or [
                {
                    "id": "artefact",
                    "kind": "artifact",
                    "artifact": "phase-0.artefact",
                    "description": "The artefact exists.",
                }
            ],
        },
    }


def default_runbook(roster: Optional[List[dict]] = None) -> dict:
    """Return a single phase runbook that matches the default playbook."""

    return {
        "slug": "test-sprint",
        "title": "Test Sprint",
        "mode": "NEXUS-Sprint",
        "duration": "1 day",
        "summary": "A runbook used by the tests.",
        "doc": "",
        "phases": [0],
        "roster": roster
        or [
            {
                "group": "Core Team",
                "activation": {"kind": "always"},
                "agents": ["builder", "checker"],
            }
        ],
    }
