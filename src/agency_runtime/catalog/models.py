"""Data model for everything the catalogue holds."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

_HEADING = re.compile(r"^##\s+(?P<title>.+?)\s*$")
_BULLET = re.compile(r"^\s*(?:[-*]|\d+\.)\s+(?P<text>.+?)\s*$")
_CODE_MARK = chr(96)
_EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def _strip_inline_code(text: str) -> str:
    """Remove inline code markers so a bullet reads as plain prose."""

    return text.replace(_CODE_MARK, "")


def _normalise(title: str) -> str:
    """Lowercase a heading title and drop any leading emoji."""

    return _EMOJI.sub("", title).strip().lower()


@dataclass(frozen=True)
class Agent:
    """A single specialist definition parsed from the corpus."""

    slug: str
    name: str
    description: str
    color: str
    emoji: str
    vibe: str
    division: str
    author: str
    body: str
    path: Path
    sections: Dict[str, List[str]] = field(default_factory=dict)

    @property
    def mission(self) -> List[str]:
        """The bullets of the core mission section."""

        return self.section_bullets("mission")

    @property
    def rules(self) -> List[str]:
        """The numbered rules that constrain how this specialist works."""

        return self.section_bullets("rules")

    @property
    def deliverables(self) -> List[str]:
        """The artefacts this specialist is accountable for."""

        return self.section_bullets("deliverables")

    @property
    def communication(self) -> List[str]:
        """The communication style rules."""

        return self.section_bullets("communication")

    def section_bullets(self, keyword: str) -> List[str]:
        """Return the bullets of the first section whose title contains a keyword."""

        for title, bullets in self.sections.items():
            if keyword in title:
                return bullets
        return []

    @property
    def is_verdict_owner(self) -> bool:
        """True when the definition claims sole authority over a verdict."""

        return "sole authority" in self.body.lower()

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the agent."""

        return {
            "slug": self.slug,
            "name": self.name,
            "description": self.description,
            "color": self.color,
            "emoji": self.emoji,
            "vibe": self.vibe,
            "division": self.division,
            "author": self.author,
            "deliverables": self.deliverables,
            "path": str(self.path),
        }


@dataclass(frozen=True)
class Division:
    """A named group of specialists with its own presentation metadata."""

    key: str
    label: str
    icon: str
    color: str
    agents: Tuple[Agent, ...] = ()

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the division."""

        return {
            "key": self.key,
            "label": self.label,
            "icon": self.icon,
            "color": self.color,
            "agent_count": len(self.agents),
        }


@dataclass(frozen=True)
class Criterion:
    """One check inside a phase quality gate."""

    id: str
    kind: str
    artifact: str
    value: Optional[object]
    description: str

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the criterion."""

        return {
            "id": self.id,
            "kind": self.kind,
            "artifact": self.artifact,
            "value": self.value,
            "description": self.description,
        }


@dataclass(frozen=True)
class Gate:
    """The quality gate that sits between two phases."""

    id: str
    name: str
    keepers: Tuple[str, ...]
    criteria: Tuple[Criterion, ...]

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the gate."""

        return {
            "id": self.id,
            "name": self.name,
            "keepers": list(self.keepers),
            "criteria": [criterion.to_dict() for criterion in self.criteria],
        }


@dataclass(frozen=True)
class Deliverable:
    """The artefact a specialist is expected to produce in a phase."""

    id: str
    agent: str
    title: str

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the deliverable."""

        return {"id": self.id, "agent": self.agent, "title": self.title}


@dataclass(frozen=True)
class Playbook:
    """The instructions for a single phase of the pipeline."""

    phase: int
    slug: str
    name: str
    objective: str
    active: Tuple[str, ...]
    on_demand: Tuple[str, ...]
    deliverables: Tuple[Deliverable, ...]
    gate: Gate

    def deliverable_for(self, slug: str) -> Optional[Deliverable]:
        """Return the deliverable owned by a specialist in this phase."""

        for deliverable in self.deliverables:
            if deliverable.agent == slug:
                return deliverable
        return None

    def deliverable_ids(self) -> Tuple[str, ...]:
        """Return every artefact id this phase declares."""

        return tuple(deliverable.id for deliverable in self.deliverables)

    def producer_of(self, artifact_id: str) -> Optional[str]:
        """Return the slug of the specialist that owns an artefact."""

        for deliverable in self.deliverables:
            if deliverable.id == artifact_id:
                return deliverable.agent
        return None

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the playbook."""

        return {
            "phase": self.phase,
            "slug": self.slug,
            "name": self.name,
            "objective": self.objective,
            "active": list(self.active),
            "on_demand": list(self.on_demand),
            "deliverables": [deliverable.to_dict() for deliverable in self.deliverables],
            "gate": self.gate.to_dict(),
        }


@dataclass(frozen=True)
class RosterGroup:
    """A named team inside a runbook with its activation rule."""

    group: str
    activation: Dict[str, object]
    agents: Tuple[str, ...]

    @property
    def kind(self) -> str:
        """The activation kind: always, phase or on-demand."""

        return str(self.activation.get("kind", "always"))

    @property
    def from_phase(self) -> Optional[int]:
        """The first phase the group is allowed to act in."""

        value = self.activation.get("from")
        return int(value) if value is not None else None

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the roster group."""

        return {
            "group": self.group,
            "activation": dict(self.activation),
            "agents": list(self.agents),
        }


@dataclass(frozen=True)
class Runbook:
    """A delivery scenario with the crew that executes it."""

    slug: str
    title: str
    mode: str
    duration: str
    summary: str
    doc: str
    phases: Tuple[int, ...]
    roster: Tuple[RosterGroup, ...]

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the runbook."""

        return {
            "slug": self.slug,
            "title": self.title,
            "mode": self.mode,
            "duration": self.duration,
            "summary": self.summary,
            "doc": self.doc,
            "phases": list(self.phases),
            "roster": [group.to_dict() for group in self.roster],
        }


def parse_sections(body: str) -> Dict[str, List[str]]:
    """Split a markdown body into sections keyed by a normalised title.

    Only level two headings start a new section. Level three headings and
    their bullets stay inside the section they belong to.
    """

    sections: Dict[str, List[str]] = {}
    current: Optional[str] = None
    for line in body.splitlines():
        heading = _HEADING.match(line)
        if heading:
            current = _normalise(heading.group("title"))
            sections.setdefault(current, [])
            continue
        if current is None:
            continue
        bullet = _BULLET.match(line)
        if bullet:
            sections[current].append(_strip_inline_code(bullet.group("text")))
    return sections
