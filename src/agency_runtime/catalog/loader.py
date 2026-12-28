"""Load and validate a corpus of agent definitions from disk.

The loader is strict on purpose. A roster that points at a specialist who
does not exist, or a division directory that the catalogue does not know
about, is a configuration bug that should surface at load time rather than
half way through a run.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ..errors import AgentDefinitionError, CorpusError, PlaybookError, RunbookError
from .frontmatter import split_frontmatter
from .models import (
    Agent,
    Criterion,
    Deliverable,
    Division,
    Gate,
    Playbook,
    RosterGroup,
    Runbook,
    parse_sections,
)

REQUIRED_AGENT_KEYS = ("name", "description", "color", "emoji", "vibe")


def _read_json(path: Path) -> dict:
    """Read a JSON document and report the path when it is invalid."""

    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as error:
        raise CorpusError(f"missing corpus file: {path}") from error
    except json.JSONDecodeError as error:
        raise CorpusError(f"invalid JSON in {path}: {error}") from error


def _as_str_tuple(value: object, context: str) -> Tuple[str, ...]:
    """Coerce a JSON list into a tuple of strings."""

    if not isinstance(value, list):
        raise CorpusError(f"{context} must be a list")
    return tuple(str(item) for item in value)


def _load_agent(path: Path, division: str) -> Agent:
    """Parse one agent definition file."""

    text = path.read_text(encoding="utf-8")
    values, body = split_frontmatter(text)
    for key in REQUIRED_AGENT_KEYS:
        if not values.get(key, "").strip():
            raise AgentDefinitionError(f"{path.name} is missing the frontmatter key: {key}")

    declared_division = values.get("division", division)
    if declared_division != division:
        raise AgentDefinitionError(
            f"{path.name} declares division {declared_division!r} but lives in {division!r}"
        )

    return Agent(
        slug=path.stem,
        name=values["name"],
        description=values["description"],
        color=values["color"],
        emoji=values["emoji"],
        vibe=values["vibe"],
        division=division,
        author=values.get("author", ""),
        body=body,
        path=path,
        sections=parse_sections(body),
    )


def _load_criterion(raw: dict, context: str) -> Criterion:
    """Build one gate criterion from its JSON form."""

    for key in ("id", "kind", "description"):
        if key not in raw:
            raise CorpusError(f"{context} is missing the criterion key: {key}")
    return Criterion(
        id=str(raw["id"]),
        kind=str(raw["kind"]),
        artifact=str(raw.get("artifact", "")),
        value=raw.get("value"),
        description=str(raw["description"]),
    )


def _load_playbook(path: Path) -> Playbook:
    """Load one phase playbook from its JSON form."""

    raw = _read_json(path)
    for key in ("phase", "slug", "name", "objective", "deliverables", "gate"):
        if key not in raw:
            raise PlaybookError(f"{path.name} is missing the playbook key: {key}")

    gate_raw = raw["gate"]
    gate = Gate(
        id=str(gate_raw.get("id", f"gate-{raw['phase']}")),
        name=str(gate_raw.get("name", "Quality Gate")),
        keepers=_as_str_tuple(gate_raw.get("keepers", []), f"{path.name} gate keepers"),
        criteria=tuple(
            _load_criterion(item, f"{path.name} gate criterion")
            for item in gate_raw.get("criteria", [])
        ),
    )

    deliverables = []
    for item in raw["deliverables"]:
        for key in ("id", "agent", "title"):
            if key not in item:
                raise PlaybookError(f"{path.name} deliverable is missing the key: {key}")
        deliverables.append(Deliverable(id=str(item["id"]), agent=str(item["agent"]), title=str(item["title"])))

    return Playbook(
        phase=int(raw["phase"]),
        slug=str(raw["slug"]),
        name=str(raw["name"]),
        objective=str(raw["objective"]),
        active=_as_str_tuple(raw.get("active", []), f"{path.name} active"),
        on_demand=_as_str_tuple(raw.get("on_demand", []), f"{path.name} on demand"),
        deliverables=tuple(deliverables),
        gate=gate,
    )


def _load_runbook(raw: dict) -> Runbook:
    """Build one runbook from its JSON form."""

    for key in ("slug", "title", "mode", "roster"):
        if key not in raw:
            raise RunbookError(f"runbook is missing the key: {key}")

    roster = []
    for group in raw["roster"]:
        for key in ("group", "agents"):
            if key not in group:
                raise RunbookError(f"runbook {raw['slug']} has a group without the key: {key}")
        activation = group.get("activation") or {"kind": "always"}
        roster.append(
            RosterGroup(
                group=str(group["group"]),
                activation=dict(activation),
                agents=_as_str_tuple(group["agents"], f"runbook {raw['slug']} group agents"),
            )
        )

    return Runbook(
        slug=str(raw["slug"]),
        title=str(raw["title"]),
        mode=str(raw["mode"]),
        duration=str(raw.get("duration", "")),
        summary=str(raw.get("summary", "")),
        doc=str(raw.get("doc", "")),
        phases=tuple(int(phase) for phase in raw.get("phases", [])),
        roster=tuple(roster),
    )


@dataclass(frozen=True)
class Catalog:
    """Everything the runtime knows about the agency."""

    root: Path
    agents: Dict[str, Agent]
    divisions: Dict[str, Division]
    runbooks: Tuple[Runbook, ...]
    playbooks: Dict[int, Playbook]

    def agent(self, slug: str) -> Agent:
        """Return one specialist by slug."""

        try:
            return self.agents[slug]
        except KeyError as error:
            raise CorpusError(f"unknown agent slug: {slug}") from error

    def division(self, key: str) -> Division:
        """Return one division by key."""

        try:
            return self.divisions[key]
        except KeyError as error:
            raise CorpusError(f"unknown division: {key}") from error

    def division_list(self) -> List[Division]:
        """Return every division ordered by label."""

        return sorted(self.divisions.values(), key=lambda division: division.label)

    def agent_list(self) -> List[Agent]:
        """Return every specialist ordered by division and name."""

        return sorted(self.agents.values(), key=lambda agent: (agent.division, agent.name))

    def runbook(self, slug: str) -> Runbook:
        """Return one runbook by slug."""

        for runbook in self.runbooks:
            if runbook.slug == slug:
                return runbook
        raise RunbookError(f"unknown runbook: {slug}")

    def search(self, query: str) -> List[Agent]:
        """Return the specialists whose identity matches a free text query."""

        needle = query.strip().lower()
        if not needle:
            return self.agent_list()
        matches = []
        for agent in self.agent_list():
            haystack = " ".join(
                [
                    agent.name,
                    agent.description,
                    agent.vibe,
                    agent.division,
                    " ".join(agent.deliverables),
                    " ".join(agent.mission),
                    " ".join(agent.rules),
                ]
            ).lower()
            if needle in haystack:
                matches.append(agent)
        return matches

    def stats(self) -> Dict[str, object]:
        """Return a summary of the catalogue for the dashboard and the CLI."""

        return {
            "agents": len(self.agents),
            "divisions": len(self.divisions),
            "runbooks": len(self.runbooks),
            "playbooks": len(self.playbooks),
            "root": str(self.root),
        }


def load_catalog(root: Path) -> Catalog:
    """Load every part of a corpus and validate that they agree with each other."""

    root = Path(root).expanduser().resolve()
    agents_dir = root / "agents"
    if not agents_dir.is_dir():
        raise CorpusError(f"corpus has no agents directory: {agents_dir}")

    divisions_raw = _read_json(root / "divisions.json")
    divisions_meta = divisions_raw.get("divisions")
    if not isinstance(divisions_meta, dict) or not divisions_meta:
        raise CorpusError("divisions.json does not define any divisions")

    agents: Dict[str, Agent] = {}
    divisions: Dict[str, Division] = {}

    for division_key in sorted(p.name for p in agents_dir.iterdir() if p.is_dir()):
        if division_key not in divisions_meta:
            raise CorpusError(f"division directory {division_key!r} is not declared in divisions.json")
        meta = divisions_meta[division_key]
        division_agents: List[Agent] = []
        for path in sorted((agents_dir / division_key).glob("*.md")):
            agent = _load_agent(path, division_key)
            if agent.slug in agents:
                raise AgentDefinitionError(f"duplicate agent slug: {agent.slug}")
            agents[agent.slug] = agent
            division_agents.append(agent)
        if not division_agents:
            raise CorpusError(f"division {division_key!r} contains no agent definitions")
        divisions[division_key] = Division(
            key=division_key,
            label=str(meta.get("label", division_key)),
            icon=str(meta.get("icon", "")),
            color=str(meta.get("color", "#64748b")),
            agents=tuple(division_agents),
        )

    for division_key in divisions_meta:
        if division_key not in divisions:
            raise CorpusError(f"divisions.json declares {division_key!r} but the directory is missing")

    playbooks: Dict[int, Playbook] = {}
    playbook_dir = root / "playbooks"
    if playbook_dir.is_dir():
        for path in sorted(playbook_dir.glob("phase-*.json")):
            playbook = _load_playbook(path)
            playbooks[playbook.phase] = playbook
    if not playbooks:
        raise CorpusError(f"corpus has no phase playbooks under {playbook_dir}")

    for playbook in playbooks.values():
        for slug in playbook.active + playbook.on_demand:
            if slug not in agents:
                raise PlaybookError(f"playbook phase {playbook.phase} references unknown agent: {slug}")
        for deliverable in playbook.deliverables:
            if deliverable.agent not in agents:
                raise PlaybookError(
                    f"playbook phase {playbook.phase} deliverable {deliverable.id} references unknown agent: {deliverable.agent}"
                )
            if deliverable.agent not in playbook.active + playbook.on_demand:
                raise PlaybookError(
                    f"playbook phase {playbook.phase} deliverable {deliverable.id} has no active producer"
                )
        declared = playbook.deliverable_ids()
        if len(set(declared)) != len(declared):
            raise PlaybookError(f"playbook phase {playbook.phase} declares a duplicate artefact id")
        for criterion in playbook.gate.criteria:
            if criterion.kind == "artifact" or criterion.artifact:
                if criterion.artifact and criterion.artifact not in declared:
                    raise PlaybookError(
                        f"playbook phase {playbook.phase} criterion {criterion.id} references an undeclared artefact"
                    )

    runbooks_raw = _read_json(root / "runbooks.json")
    runbook_list = runbooks_raw.get("runbooks")
    if not isinstance(runbook_list, list) or not runbook_list:
        raise RunbookError("runbooks.json does not define any runbooks")
    runbooks = tuple(_load_runbook(raw) for raw in runbook_list)

    for runbook in runbooks:
        if not runbook.phases:
            raise RunbookError(f"runbook {runbook.slug} does not select any phase")
        for phase in runbook.phases:
            if phase not in playbooks:
                raise RunbookError(f"runbook {runbook.slug} selects unknown phase {phase}")
        for group in runbook.roster:
            for slug in group.agents:
                if slug not in agents:
                    raise RunbookError(f"runbook {runbook.slug} references unknown agent: {slug}")
            if group.kind == "phase" and group.from_phase is None:
                raise RunbookError(f"runbook {runbook.slug} group {group.group} has no from phase")

    return Catalog(
        root=root,
        agents=agents,
        divisions=divisions,
        runbooks=runbooks,
        playbooks=playbooks,
    )
