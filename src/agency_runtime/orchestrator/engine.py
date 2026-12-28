"""The phase engine: drive the pipeline, hold the gates, escalate when it breaks.

The engine is the runtime's control loop. For every phase it works out who
is allowed to act, opens a handoff for each of them, collects the artefacts
they produce and submits the phase to its quality gate. A gate that fails
sends the phase back with the failure report, up to the retry budget. When
the budget is exhausted the pipeline stops with an escalation instead of
burning more attempts.
"""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional, Sequence

from ..catalog.loader import Catalog
from ..catalog.models import Agent, Criterion, Gate, Playbook, Runbook
from ..errors import ConfigurationError
from ..team.builder import Team, build_team
from .handoff import Handoff, build_handoff
from .providers import AgentRequest, AgentResponse, Provider

ORCHESTRATOR_SLUG = "agents-orchestrator"
PASS = "pass"
FAIL = "fail"
SKIP = "skip"


def _now() -> str:
    """Return the current UTC timestamp in ISO 8601 form."""

    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _section_bullets(content: str, title: str) -> List[str]:
    """Return the bullet lines of a markdown section."""

    pattern = re.compile(rf"^##\s+{re.escape(title)}\s*$", re.IGNORECASE)
    bullets: List[str] = []
    inside = False
    for line in content.splitlines():
        if line.startswith("## "):
            inside = bool(pattern.match(line))
            continue
        if inside and re.match(r"^\s*-\s+", line):
            bullets.append(line.strip())
    return bullets


@dataclass
class CriterionResult:
    """The outcome of a single gate criterion."""

    criterion_id: str
    kind: str
    artifact: str
    description: str
    status: str
    detail: str

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the result."""

        return {
            "criterion_id": self.criterion_id,
            "kind": self.kind,
            "artifact": self.artifact,
            "description": self.description,
            "status": self.status,
            "detail": self.detail,
        }


@dataclass
class GateResult:
    """The verdict of one quality gate evaluation."""

    gate_id: str
    name: str
    phase: int
    attempt: int
    status: str
    keepers: List[str]
    criteria: List[CriterionResult]
    evaluated_at: str

    @property
    def failures(self) -> List[CriterionResult]:
        """Return the criteria that failed."""

        return [result for result in self.criteria if result.status == FAIL]

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the verdict."""

        return {
            "gate_id": self.gate_id,
            "name": self.name,
            "phase": self.phase,
            "attempt": self.attempt,
            "status": self.status,
            "keepers": list(self.keepers),
            "evaluated_at": self.evaluated_at,
            "criteria": [result.to_dict() for result in self.criteria],
        }


@dataclass
class PhaseRecord:
    """What happened during one phase."""

    phase: int
    slug: str
    name: str
    objective: str
    members: List[str] = field(default_factory=list)
    skipped: List[str] = field(default_factory=list)
    artifacts: List[str] = field(default_factory=list)
    gates: List[GateResult] = field(default_factory=list)
    status: str = "pending"
    started_at: str = ""
    finished_at: str = ""

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the phase record."""

        return {
            "phase": self.phase,
            "slug": self.slug,
            "name": self.name,
            "objective": self.objective,
            "members": list(self.members),
            "skipped": list(self.skipped),
            "artifacts": list(self.artifacts),
            "gates": [gate.to_dict() for gate in self.gates],
            "status": self.status,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
        }


@dataclass
class RunState:
    """The complete state of a run."""

    run_id: str
    project: str
    runbook: str
    mode: str
    provider: str
    model: str
    status: str = "running"
    started_at: str = field(default_factory=_now)
    finished_at: str = ""
    phases: List[PhaseRecord] = field(default_factory=list)
    artifacts: Dict[str, str] = field(default_factory=dict)
    artifact_meta: Dict[str, Dict[str, object]] = field(default_factory=dict)
    handoffs: List[Handoff] = field(default_factory=list)
    escalations: List[Dict[str, object]] = field(default_factory=list)
    gate_history: List[GateResult] = field(default_factory=list)
    team: List[Dict[str, object]] = field(default_factory=list)
    error: str = ""

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the run state."""

        return {
            "run_id": self.run_id,
            "project": self.project,
            "runbook": self.runbook,
            "mode": self.mode,
            "provider": self.provider,
            "model": self.model,
            "status": self.status,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "phases": [phase.to_dict() for phase in self.phases],
            "artifacts": sorted(self.artifacts),
            "artifact_meta": self.artifact_meta,
            "handoffs": [handoff.to_dict() for handoff in self.handoffs],
            "escalations": self.escalations,
            "gate_history": [gate.to_dict() for gate in self.gate_history],
            "team": self.team,
            "error": self.error,
        }


def evaluate_criterion(
    criterion: Criterion,
    playbook: Playbook,
    activated: Sequence[str],
    artifacts: Dict[str, str],
) -> CriterionResult:
    """Evaluate one gate criterion against the artefacts of a phase."""

    def result(status: str, detail: str) -> CriterionResult:
        return CriterionResult(
            criterion_id=criterion.id,
            kind=criterion.kind,
            artifact=criterion.artifact,
            description=criterion.description,
            status=status,
            detail=detail,
        )

    if criterion.kind == "count":
        prefix = f"phase-{playbook.phase}."
        produced = [key for key in artifacts if key.startswith(prefix)]
        required = int(criterion.value or 0)
        if len(produced) >= required:
            return result(PASS, f"{len(produced)} artefact(s) produced, {required} required")
        return result(FAIL, f"{len(produced)} artefact(s) produced, {required} required")

    if not criterion.artifact:
        return result(FAIL, "criterion does not name an artefact")

    producer = playbook.producer_of(criterion.artifact)
    if producer is None:
        return result(FAIL, f"artefact {criterion.artifact} is not declared by phase {playbook.phase}")
    if producer not in activated:
        return result(SKIP, f"no activated team member produces {criterion.artifact}")

    content = artifacts.get(criterion.artifact)
    if content is None:
        return result(FAIL, f"{criterion.artifact} was not produced")

    if criterion.kind == "artifact":
        return result(PASS, f"{criterion.artifact} was produced")

    if criterion.kind == "min-length":
        required = int(criterion.value or 0)
        length = len(content.strip())
        if length >= required:
            return result(PASS, f"{length} characters, {required} required")
        return result(FAIL, f"{length} characters, {required} required")

    if criterion.kind == "min-items":
        required = int(criterion.value or 0)
        bullets = _section_bullets(content, "Deliverables")
        if len(bullets) >= required:
            return result(PASS, f"{len(bullets)} deliverable item(s), {required} required")
        return result(FAIL, f"{len(bullets)} deliverable item(s), {required} required")

    if criterion.kind == "section":
        heading = str(criterion.value or "")
        if re.search(rf"^##\s+{re.escape(heading)}\s*$", content, re.IGNORECASE | re.MULTILINE):
            return result(PASS, f"section '{heading}' is present")
        return result(FAIL, f"section '{heading}' is missing")

    if criterion.kind == "contains":
        needle = str(criterion.value or "")
        if needle in content:
            return result(PASS, f"contains '{needle}'")
        return result(FAIL, f"does not contain '{needle}'")

    if criterion.kind == "not-contains":
        needle = str(criterion.value or "")
        if needle not in content:
            return result(PASS, f"does not contain '{needle}'")
        return result(FAIL, f"contains '{needle}'")

    return result(FAIL, f"unknown criterion kind: {criterion.kind}")


def evaluate_gate(
    gate: Gate,
    playbook: Playbook,
    activated: Sequence[str],
    artifacts: Dict[str, str],
    attempt: int = 1,
) -> GateResult:
    """Evaluate a whole gate and return its verdict."""

    criteria = [
        evaluate_criterion(criterion, playbook, activated, artifacts)
        for criterion in gate.criteria
    ]
    failed = [item for item in criteria if item.status == FAIL]
    status = FAIL if failed else PASS
    return GateResult(
        gate_id=gate.id,
        name=gate.name,
        phase=playbook.phase,
        attempt=attempt,
        status=status,
        keepers=list(gate.keepers),
        criteria=criteria,
        evaluated_at=_now(),
    )


class Orchestrator:
    """Run a delivery pipeline for a runbook."""

    def __init__(self, catalog: Catalog, provider: Optional[Provider] = None, max_attempts: int = 3) -> None:
        """Store the catalogue, the provider and the retry budget."""

        self.catalog = catalog
        self.provider = provider
        self.max_attempts = max(1, max_attempts)

    def build_team(self, runbook: Runbook) -> Team:
        """Assemble the crew for a runbook."""

        return build_team(runbook, self.catalog.agents)

    def run(self, runbook_slug: str, project: str, run_id: Optional[str] = None) -> RunState:
        """Execute the whole pipeline for a runbook and return its state."""

        from .providers import DeterministicProvider  # local import keeps the module graph flat

        provider = self.provider or DeterministicProvider()
        runbook = self.catalog.runbook(runbook_slug)
        team = self.build_team(runbook)

        identifier = run_id or self._make_run_id(project, runbook.slug)
        state = RunState(
            run_id=identifier,
            project=project,
            runbook=runbook.slug,
            mode=runbook.mode,
            provider=getattr(provider, "name", "deterministic"),
            model=getattr(provider, "model", "offline"),
            team=[member.to_dict() for member in team.members],
        )

        for phase_number in runbook.phases:
            playbook = self.catalog.playbooks.get(phase_number)
            if playbook is None:
                raise ConfigurationError(f"runbook {runbook.slug} selects unknown phase {phase_number}")
            record = self._run_phase(state, playbook, team, project, provider)
            state.phases.append(record)
            if record.status != "passed":
                break

        state.finished_at = _now()
        if state.status == "running":
            state.status = "completed" if all(phase.status == "passed" for phase in state.phases) else "incomplete"
        return state

    def _make_run_id(self, project: str, runbook_slug: str) -> str:
        """Build a readable, unique identifier for a run."""

        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        digest = hashlib.sha1(f"{project}:{runbook_slug}:{uuid.uuid4()}".encode("utf-8")).hexdigest()[:6]
        slug = re.sub(r"[^a-z0-9]+", "-", project.lower()).strip("-") or "project"
        return f"{slug}-{runbook_slug}-{stamp}-{digest}"

    def _run_phase(
        self,
        state: RunState,
        playbook: Playbook,
        team: Team,
        project: str,
        provider: Provider,
    ) -> PhaseRecord:
        """Execute one phase, including the gate and the retry loop."""

        record = PhaseRecord(
            phase=playbook.phase,
            slug=playbook.slug,
            name=playbook.name,
            objective=playbook.objective,
            started_at=_now(),
        )
        members = team.members_for_phase(playbook.phase, playbook)
        activated = [member.slug for member in members]

        record.members = list(activated)
        for member in members:
            if playbook.deliverable_for(member.slug) is None:
                record.skipped.append(member.slug)

        feedback: List[str] = []
        for attempt in range(1, self.max_attempts + 1):
            self._produce_phase_artifacts(state, playbook, members, project, provider, attempt, feedback)

            gate_result = evaluate_gate(
                playbook.gate,
                playbook,
                activated,
                state.artifacts,
                attempt=attempt,
            )
            record.gates.append(gate_result)
            state.gate_history.append(gate_result)

            if gate_result.status == PASS:
                record.status = "passed"
                record.artifacts = [
                    deliverable.id
                    for deliverable in playbook.deliverables
                    if deliverable.id in state.artifacts
                ]
                break

            feedback = [
                f"{result.description} (check '{result.criterion_id}': {result.detail})"
                for result in gate_result.failures
            ]
        else:
            record.status = "escalated"
            state.status = "escalated"
            state.escalations.append(
                {
                    "phase": playbook.phase,
                    "phase_name": playbook.name,
                    "gate": playbook.gate.id,
                    "attempts": self.max_attempts,
                    "owner": ORCHESTRATOR_SLUG,
                    "blocking": [
                        {
                            "criterion": result.criterion_id,
                            "description": result.description,
                            "detail": result.detail,
                        }
                        for result in record.gates[-1].failures
                    ],
                    "options": ["fix", "descope", "accept with risk"],
                    "recommendation": "fix",
                    "raised_at": _now(),
                }
            )

        record.finished_at = _now()
        return record

    def _produce_phase_artifacts(
        self,
        state: RunState,
        playbook: Playbook,
        members: Sequence,
        project: str,
        provider: Provider,
        attempt: int,
        feedback: Sequence[str],
    ) -> None:
        """Ask every active specialist for the artefact it owns."""

        for member in members:
            deliverable = playbook.deliverable_for(member.slug)
            if deliverable is None:
                continue
            agent: Agent = member.agent
            handoff = self._build_handoff(state, playbook, member, project)
            state.handoffs.append(handoff)
            inputs = self._upstream_inputs(state, playbook)
            request = AgentRequest(
                agent=agent,
                deliverable_id=deliverable.id,
                deliverable_title=deliverable.title,
                phase=playbook.phase,
                phase_name=playbook.name,
                phase_objective=playbook.objective,
                project=project,
                brief=playbook.objective,
                inputs=inputs,
                input_bodies={key: state.artifacts[key] for key in inputs},
                acceptance_criteria=self._acceptance_criteria(agent, deliverable.title),
                attempt=attempt,
                feedback=tuple(feedback) if attempt > 1 else (),
            )
            response: AgentResponse = provider.complete(request)
            state.artifacts[deliverable.id] = response.content
            state.artifact_meta[deliverable.id] = {
                "agent": agent.slug,
                "agent_name": agent.name,
                "division": agent.division,
                "phase": playbook.phase,
                "title": deliverable.title,
                "attempt": attempt,
                "provider": response.provider,
                "model": response.model,
                "characters": len(response.content),
            }

    def _upstream_inputs(self, state: RunState, playbook: Playbook) -> List[str]:
        """Return the artefacts from earlier phases that this phase may read."""

        prefix = f"phase-{playbook.phase}."
        return sorted(
            key for key in state.artifacts if key.startswith("phase-") and not key.startswith(prefix)
        )

    def _acceptance_criteria(self, agent: Agent, title: str) -> List[str]:
        """Derive acceptance criteria for an artefact from the definition."""

        criteria = [f"{title} answers the phase objective without inventing scope."]
        criteria.extend(agent.rules[:2])
        return criteria

    def _build_handoff(self, state: RunState, playbook: Playbook, member, project: str) -> Handoff:
        """Open the handoff that carries context into a specialist's work."""

        deliverable = playbook.deliverable_for(member.slug)
        title = deliverable.title if deliverable else "phase work"
        inputs = self._upstream_inputs(state, playbook)
        return build_handoff(
            from_agent=ORCHESTRATOR_SLUG,
            to_agent=member.agent.name,
            phase=playbook.phase,
            phase_name=playbook.name,
            task_reference=deliverable.id if deliverable else f"phase-{playbook.phase}",
            priority="High",
            timestamp=_now(),
            project=project,
            current_state=(
                f"{len(inputs)} artefact(s) produced in the earlier phases; "
                f"{len(playbook.deliverables)} artefact(s) declared for this phase."
            ),
            relevant_files=list(inputs),
            dependencies=[f"phase-{playbook.phase - 1} gate passed"] if playbook.phase > 0 else [],
            constraints=[f"Group: {member.group}", f"Activation: {member.activation.describe()}"],
            what_is_needed=f"Produce {title} for phase {playbook.phase} of the {playbook.name} phase.",
            acceptance_criteria=self._acceptance_criteria(member.agent, title),
            references=list(inputs),
            must_pass=list(member.agent.rules[:2]),
            evidence_required=[
                "Each acceptance criterion tied to a verifiable artefact",
                "The rule references that justify the approach",
            ],
            next_handoff=f"Quality gate '{playbook.gate.name}' reviews this artefact before the next phase.",
            from_slug=ORCHESTRATOR_SLUG,
            to_slug=member.slug,
        )
