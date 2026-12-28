"""The handoff envelope that carries context between specialists.

A handoff is the only channel through which a specialist learns what came
before. It has to carry the project state, the concrete deliverable that is
requested, the acceptance criteria that will be judged, and the quality bar
that the receiving agent is held to.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence


@dataclass(frozen=True)
class Handoff:
    """A structured transfer of work between two specialists."""

    from_agent: str
    to_agent: str
    phase: int
    phase_name: str
    task_reference: str
    priority: str
    timestamp: str
    project: str
    current_state: str
    relevant_files: Sequence[str] = field(default_factory=tuple)
    dependencies: Sequence[str] = field(default_factory=tuple)
    constraints: Sequence[str] = field(default_factory=tuple)
    what_is_needed: str = ""
    acceptance_criteria: Sequence[str] = field(default_factory=tuple)
    references: Sequence[str] = field(default_factory=tuple)
    must_pass: Sequence[str] = field(default_factory=tuple)
    evidence_required: Sequence[str] = field(default_factory=tuple)
    next_handoff: str = ""
    from_slug: str = ""
    to_slug: str = ""

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the handoff."""

        return {
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "phase": self.phase,
            "phase_name": self.phase_name,
            "task_reference": self.task_reference,
            "priority": self.priority,
            "timestamp": self.timestamp,
            "project": self.project,
            "current_state": self.current_state,
            "relevant_files": list(self.relevant_files),
            "dependencies": list(self.dependencies),
            "constraints": list(self.constraints),
            "what_is_needed": self.what_is_needed,
            "acceptance_criteria": list(self.acceptance_criteria),
            "references": list(self.references),
            "must_pass": list(self.must_pass),
            "evidence_required": list(self.evidence_required),
            "next_handoff": self.next_handoff,
            "from_slug": self.from_slug,
            "to_slug": self.to_slug,
        }

    def to_markdown(self) -> str:
        """Render the handoff as the document that travels with the work."""

        def rows(items: Sequence[str]) -> str:
            if not items:
                return "- none"
            return "\n".join(f"- {item}" for item in items)

        checked = "\n".join(f"- [ ] {item}" for item in self.acceptance_criteria) or "- [ ] no criteria supplied"

        return "\n".join(
            [
                f"# Handoff: {self.from_agent} to {self.to_agent}",
                "",
                "## Metadata",
                "",
                "| Field | Value |",
                "|-------|-------|",
                f"| **From** | {self.from_agent} |",
                f"| **To** | {self.to_agent} |",
                f"| **Phase** | {self.phase} - {self.phase_name} |",
                f"| **Task Reference** | {self.task_reference} |",
                f"| **Priority** | {self.priority} |",
                f"| **Timestamp** | {self.timestamp} |",
                "",
                "## Context",
                "",
                f"**Project**: {self.project}",
                "",
                f"**Current State**: {self.current_state}",
                "",
                "**Relevant Artefacts**:",
                rows(self.relevant_files),
                "",
                "**Dependencies**:",
                rows(self.dependencies),
                "",
                "**Constraints**:",
                rows(self.constraints),
                "",
                "## Deliverable Request",
                "",
                f"**What is needed**: {self.what_is_needed}",
                "",
                "**Acceptance criteria**:",
                checked,
                "",
                "**Reference materials**:",
                rows(self.references),
                "",
                "## Quality Expectations",
                "",
                "**Must pass**:",
                rows(self.must_pass),
                "",
                "**Evidence required**:",
                rows(self.evidence_required),
                "",
                f"**Handoff to next**: {self.next_handoff}",
                "",
            ]
        )


def build_handoff(
    *,
    from_agent: str,
    to_agent: str,
    phase: int,
    phase_name: str,
    task_reference: str,
    priority: str,
    timestamp: str,
    project: str,
    current_state: str,
    relevant_files: List[str],
    dependencies: List[str],
    constraints: List[str],
    what_is_needed: str,
    acceptance_criteria: List[str],
    references: List[str],
    must_pass: List[str],
    evidence_required: List[str],
    next_handoff: str,
    from_slug: str = "",
    to_slug: str = "",
) -> Handoff:
    """Create a handoff envelope from its parts."""

    return Handoff(
        from_agent=from_agent,
        to_agent=to_agent,
        phase=phase,
        phase_name=phase_name,
        task_reference=task_reference,
        priority=priority,
        timestamp=timestamp,
        project=project,
        current_state=current_state,
        relevant_files=tuple(relevant_files),
        dependencies=tuple(dependencies),
        constraints=tuple(constraints),
        what_is_needed=what_is_needed,
        acceptance_criteria=tuple(acceptance_criteria),
        references=tuple(references),
        must_pass=tuple(must_pass),
        evidence_required=tuple(evidence_required),
        next_handoff=next_handoff,
        from_slug=from_slug,
        to_slug=to_slug,
    )
