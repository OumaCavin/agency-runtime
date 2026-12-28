"""Resolve a runbook roster into the crew that actually works a phase.

Every roster group carries an activation rule that answers one question:
when is this group allowed to act? The three kinds mirror the doctrine the
agency corpus uses: a core team that is always present, a group that joins
at a given phase, and a support group that only turns up when the phase
calls for it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from ..catalog.models import Agent, Playbook, RosterGroup, Runbook
from ..errors import RunbookError

ALWAYS = "always"
PHASE = "phase"
ON_DEMAND = "on-demand"


@dataclass(frozen=True)
class Activation:
    """When a team member is allowed to act."""

    kind: str
    from_phase: Optional[int] = None

    @classmethod
    def from_group(cls, group: RosterGroup) -> "Activation":
        """Build an activation rule from a roster group."""

        kind = group.kind
        if kind not in (ALWAYS, PHASE, ON_DEMAND):
            raise RunbookError(f"unknown activation kind: {kind}")
        return cls(kind=kind, from_phase=group.from_phase)

    def permits(self, slug: str, phase: int, playbook: Playbook) -> bool:
        """Return True when the member may act in the given phase."""

        if self.kind == ALWAYS:
            return True
        if self.kind == PHASE:
            return self.from_phase is not None and phase >= self.from_phase
        return slug in playbook.on_demand

    def describe(self) -> str:
        """Return a human readable description of the rule."""

        if self.kind == PHASE:
            return f"from phase {self.from_phase}"
        if self.kind == ON_DEMAND:
            return "on demand"
        return "always"

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the activation."""

        return {"kind": self.kind, "from_phase": self.from_phase}


@dataclass(frozen=True)
class TeamMember:
    """One specialist on the crew, with the group that owns them."""

    agent: Agent
    group: str
    activation: Activation

    @property
    def slug(self) -> str:
        """The slug of the specialist."""

        return self.agent.slug

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the member."""

        return {
            "slug": self.slug,
            "name": self.agent.name,
            "division": self.agent.division,
            "group": self.group,
            "activation": self.activation.to_dict(),
        }


@dataclass(frozen=True)
class Team:
    """The crew assembled for a runbook."""

    runbook: Runbook
    members: Tuple[TeamMember, ...]

    def members_for_phase(self, phase: int, playbook: Playbook) -> List[TeamMember]:
        """Return the members that may act in a phase, in roster order."""

        eligible = set(playbook.active) | set(playbook.on_demand)
        selected = []
        for member in self.members:
            if member.slug not in eligible:
                continue
            if member.activation.permits(member.slug, phase, playbook):
                selected.append(member)
        return selected

    def member(self, slug: str) -> Optional[TeamMember]:
        """Return one member by slug."""

        for member in self.members:
            if member.slug == slug:
                return member
        return None

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the team."""

        return {
            "runbook": self.runbook.slug,
            "mode": self.runbook.mode,
            "size": len(self.members),
            "members": [member.to_dict() for member in self.members],
        }


def build_team(runbook: Runbook, agents: Dict[str, Agent]) -> Team:
    """Assemble the crew described by a runbook roster."""

    members: List[TeamMember] = []
    seen = set()
    for group in runbook.roster:
        activation = Activation.from_group(group)
        for slug in group.agents:
            if slug in seen:
                raise RunbookError(f"agent {slug} appears more than once in the roster of {runbook.slug}")
            seen.add(slug)
            agent = agents.get(slug)
            if agent is None:
                raise RunbookError(f"runbook {runbook.slug} references unknown agent: {slug}")
            members.append(TeamMember(agent=agent, group=group.group, activation=activation))
    return Team(runbook=runbook, members=tuple(members))
