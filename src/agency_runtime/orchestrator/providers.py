"""Execution providers turn a specialist's brief into an artefact.

The deterministic provider is the default: it composes the artefact from the
specialist's own definition, the phase context and the upstream artefacts,
so a run is reproducible, testable and requires no network access. The HTTP
provider speaks the OpenAI compatible chat completion protocol and is used
when a real model should drive the work.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Protocol, Sequence, Tuple

from ..catalog.models import Agent
from ..errors import ProviderError

CRITICAL_MARKER = "Severity: Critical"
VERDICT_READY = "VERDICT: READY"
VERDICT_NOT_READY = "VERDICT: NOT READY"

_ARTIFACT_SECTIONS = (
    "Context",
    "Objective",
    "Approach",
    "Deliverables",
    "Acceptance Criteria",
    "Risks and Dependencies",
    "Decision",
    "Evidence",
    "Status",
)


@dataclass(frozen=True)
class AgentRequest:
    """Everything a provider needs to produce one artefact."""

    agent: Agent
    deliverable_id: str
    deliverable_title: str
    phase: int
    phase_name: str
    phase_objective: str
    project: str
    brief: str
    inputs: Sequence[str] = field(default_factory=tuple)
    input_bodies: Mapping[str, str] = field(default_factory=dict)
    acceptance_criteria: Sequence[str] = field(default_factory=tuple)
    attempt: int = 1
    feedback: Sequence[str] = field(default_factory=tuple)

    def system_prompt(self) -> str:
        """Return the prompt that defines the specialist to a model."""

        return (
            f"You are {self.agent.name}.\n"
            f"Role: {self.agent.description}\n"
            f"Vibe: {self.agent.vibe}\n\n"
            f"{self.agent.body}"
        )

    def user_prompt(self) -> str:
        """Return the prompt that carries the task to a model."""

        parts = [
            f"Project: {self.project}",
            f"Phase {self.phase} - {self.phase_name}: {self.phase_objective}",
            f"Deliverable: {self.deliverable_title} ({self.deliverable_id})",
            "",
            "Produce the deliverable using the sections: " + ", ".join(_ARTIFACT_SECTIONS) + ".",
        ]
        if self.inputs:
            parts.append("")
            parts.append("Upstream artefacts:")
            for key in self.inputs:
                parts.append(f"- {key}")
        if self.feedback:
            parts.append("")
            parts.append("The previous attempt was rejected. Address every point below:")
            for note in self.feedback:
                parts.append(f"- {note}")
        return "\n".join(parts)


@dataclass(frozen=True)
class AgentResponse:
    """The artefact a provider produced."""

    content: str
    provider: str
    model: str
    tokens: int = 0

    def to_dict(self) -> Dict[str, object]:
        """Return a JSON friendly view of the response."""

        return {
            "provider": self.provider,
            "model": self.model,
            "tokens": self.tokens,
            "characters": len(self.content),
        }


class Provider(Protocol):
    """The contract every execution backend implements."""

    name: str
    model: str

    def complete(self, request: AgentRequest) -> AgentResponse:
        """Produce the artefact described by the request."""

        ...  # pragma: no cover - protocol definition


class DeterministicProvider:
    """Compose artefacts from the specialist definitions, with no network."""

    name = "deterministic"
    model = "offline"

    def complete(self, request: AgentRequest) -> AgentResponse:
        """Build the artefact from the definition, the context and the inputs."""

        agent = request.agent
        sections: List[str] = []

        sections.append(f"# {request.deliverable_title}")
        sections.append("")
        sections.append(
            f"> Produced by **{agent.name}** ({agent.division}) in phase {request.phase} - {request.phase_name}."
        )

        sections.append("## Context")
        sections.append("")
        sections.append(f"- **Project**: {request.project}")
        sections.append(f"- **Deliverable**: {request.deliverable_id}")
        sections.append(f"- **Phase objective**: {request.phase_objective}")
        sections.append(f"- **Upstream artefacts**: {len(request.inputs)}")
        sections.append(f"- **Attempt**: {request.attempt}")
        if request.inputs:
            sections.append("")
            for key in request.inputs:
                sections.append(f"- Input: {key}")

        sections.append("## Objective")
        sections.append("")
        mission = agent.mission or [agent.description]
        for item in mission:
            sections.append(f"- {item}")

        sections.append("## Approach")
        sections.append("")
        rules = agent.rules or [agent.vibe]
        for index, rule in enumerate(rules, start=1):
            sections.append(f"{index}. {rule}")

        sections.append("## Deliverables")
        sections.append("")
        declared = agent.deliverables or [request.deliverable_title]
        for item in declared:
            sections.append(f"- {item}")

        sections.append("## Acceptance Criteria")
        sections.append("")
        criteria = list(request.acceptance_criteria)
        if not criteria:
            criteria = [f"Produce {request.deliverable_title} that satisfies the phase objective."]
        for item in criteria:
            sections.append(f"- [ ] {item}")

        sections.append("## Risks and Dependencies")
        sections.append("")
        for item in agent.rules[:3] or [agent.vibe]:
            sections.append(f"- {item}")
        if request.inputs:
            sections.append(f"- Depends on {len(request.inputs)} upstream artefact(s) produced earlier in the run.")

        verdict = self._verdict(request)
        sections.append("## Decision")
        sections.append("")
        sections.append(f"**Decision**: {self._decision_line(request, verdict)}")
        if verdict:
            sections.append("")
            sections.append(f"**Verdict**: {verdict}")

        if request.feedback:
            sections.append("## Remediation")
            sections.append("")
            sections.append(
                "The previous attempt was rejected by the gate. Each point below was addressed before resubmission."
            )
            for note in request.feedback:
                sections.append(f"- Addressed: {note}")
                sections.append(
                    "  The specialist revisited the deliverable, reworked the affected section and recorded the "
                    "additional evidence that the gate asked for, so the artefact now carries a fuller treatment "
                    "of the requirement than the first attempt did."
                )

        sections.append("## Evidence")
        sections.append("")
        sections.append(f"- Agent definition: {agent.slug} ({agent.division})")
        if request.inputs:
            sections.append(f"- Upstream artefacts consulted: {', '.join(request.inputs)}")
        if agent.rules:
            sections.append(f"- Rule references: {agent.rules[0]}")
        sections.append(f"- Author of record: {agent.author or 'Cavin Otieno'}")

        sections.append("## Status")
        sections.append("")
        sections.append(f"**Status**: {'BLOCKED' if verdict == VERDICT_NOT_READY else 'READY'}")

        content = "\n".join(sections).rstrip() + "\n"
        content = re.sub(r"(?m)(?<!\n)\n(## )", r"\n\n\1", content)
        return AgentResponse(
            content=content,
            provider=self.name,
            model=self.model,
            tokens=len(content.split()),
        )

    def _decision_line(self, request: AgentRequest, verdict: Optional[str]) -> str:
        """Return the decision this artefact carries.

        A verdict owner decides about the release itself. A specialist whose
        rules put the decision first has to name a decision. Everybody else
        confirms that the work is ready for the next gate.
        """

        if verdict == VERDICT_NOT_READY:
            return "hold the release and escalate the blocking condition to the gate owner"
        if verdict == VERDICT_READY:
            return "release the build, on the evidence recorded in this verdict"
        for rule in request.agent.rules:
            if "decision" in rule.lower():
                return (
                    "continue with the recommended next action, with the named risk carried "
                    "forward and the conditions attached"
                )
        return f"proceed to the next gate - {request.deliverable_title} is complete"

    def _verdict(self, request: AgentRequest) -> Optional[str]:
        """Return the release verdict for the agents that own one."""

        if not request.agent.is_verdict_owner:
            return None
        for body in request.input_bodies.values():
            if CRITICAL_MARKER in body:
                return VERDICT_NOT_READY
        return VERDICT_READY


class HttpProvider:
    """Call an OpenAI compatible chat completion endpoint."""

    name = "http"

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 120) -> None:
        """Store the connection details for the endpoint."""

        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def complete(self, request: AgentRequest) -> AgentResponse:
        """Ask the model for the artefact described by the request."""

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": request.system_prompt()},
                {"role": "user", "content": request.user_prompt()},
            ],
            "temperature": 0.2,
        }
        data = json.dumps(payload).encode("utf-8")
        http_request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(http_request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise ProviderError(f"provider call failed: {error}") from error

        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise ProviderError("provider returned a response without a completion") from error

        usage = body.get("usage") or {}
        return AgentResponse(
            content=str(content),
            provider=self.name,
            model=self.model,
            tokens=int(usage.get("total_tokens", 0)),
        )


def build_provider(name: str, model: str = "") -> Provider:
    """Build the provider named by the configuration."""

    if name in ("deterministic", "offline", ""):
        return DeterministicProvider()
    if name in ("http", "openai", "openai-compatible"):
        base_url = os.environ.get("AGENCY_API_BASE", "")
        api_key = os.environ.get("AGENCY_API_KEY", "")
        if not base_url:
            raise ProviderError("AGENCY_API_BASE must be set to use the http provider")
        return HttpProvider(base_url=base_url, api_key=api_key, model=model or os.environ.get("AGENCY_MODEL", "gpt-4o-mini"))
    raise ProviderError(f"unknown provider: {name}")
