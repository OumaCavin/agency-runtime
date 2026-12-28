"""Tests for the execution providers."""

from __future__ import annotations

import pytest

from agency_runtime.errors import ProviderError
from agency_runtime.orchestrator.providers import (
    CRITICAL_MARKER,
    VERDICT_NOT_READY,
    VERDICT_READY,
    AgentRequest,
    DeterministicProvider,
    build_provider,
)


def make_request(catalog, slug: str, inputs=None, bodies=None, attempt: int = 1, feedback=()):
    """Build a request for one specialist."""

    agent = catalog.agent(slug)
    return AgentRequest(
        agent=agent,
        deliverable_id="phase-0.artefact",
        deliverable_title="Test Artefact",
        phase=0,
        phase_name="Build",
        phase_objective="Build the thing.",
        project="Test Project",
        brief="Build the thing.",
        inputs=tuple(inputs or ()),
        input_bodies=dict(bodies or {}),
        attempt=attempt,
        feedback=tuple(feedback),
    )


def test_the_artefact_uses_the_standard_sections(catalog):
    """Every artefact carries the sections the runtime promises."""

    response = DeterministicProvider().complete(make_request(catalog, "engineering-backend-architect"))

    for heading in ("## Context", "## Objective", "## Approach", "## Deliverables", "## Acceptance Criteria", "## Status"):
        assert heading in response.content


def test_the_artefact_is_composed_from_the_definition(catalog):
    """The content comes from the specialist definition, not from a template."""

    response = DeterministicProvider().complete(make_request(catalog, "engineering-backend-architect"))

    assert "Backend Architect" in response.content
    assert "idempotent" in response.content.lower()
    assert "Test Project" in response.content


def test_the_verdict_owner_reports_ready(catalog):
    """The reality checker issues a positive verdict when nothing is broken."""

    response = DeterministicProvider().complete(make_request(catalog, "testing-reality-checker"))

    assert VERDICT_READY in response.content
    assert VERDICT_NOT_READY not in response.content


def test_a_critical_defect_blocks_the_verdict(catalog):
    """A critical defect in an upstream artefact blocks the release."""

    bodies = {"phase-3.verdicts": f"{CRITICAL_MARKER} - the checkout flow is broken."}
    response = DeterministicProvider().complete(
        make_request(catalog, "testing-reality-checker", inputs=["phase-3.verdicts"], bodies=bodies)
    )

    assert VERDICT_NOT_READY in response.content
    assert "BLOCKED" in response.content


def test_a_specialist_without_authority_sends_no_verdict(catalog):
    """Only a specialist that claims the authority issues a verdict."""

    response = DeterministicProvider().complete(make_request(catalog, "engineering-backend-architect"))

    assert VERDICT_READY not in response.content
    assert VERDICT_NOT_READY not in response.content


def test_the_feedback_is_answered_in_the_remediation_section(catalog):
    """A rejected attempt is answered point by point."""

    provider = DeterministicProvider()
    first = provider.complete(make_request(catalog, "engineering-backend-architect"))
    second = provider.complete(
        make_request(catalog, "engineering-backend-architect", attempt=2, feedback=["The contract is missing the error envelope."])
    )

    assert "## Remediation" in second.content
    assert "The contract is missing the error envelope." in second.content
    assert len(second.content) > len(first.content)


def test_the_upstream_artefacts_are_listed(catalog):
    """The artefact records the upstream artefacts it was given."""

    response = DeterministicProvider().complete(
        make_request(catalog, "engineering-backend-architect", inputs=["phase-0.artefact"])
    )

    assert "phase-0.artefact" in response.content


def test_the_system_prompt_defines_the_specialist(catalog):
    """The prompt handed to a model carries the definition."""

    prompt = make_request(catalog, "engineering-backend-architect").system_prompt()

    assert "Backend Architect" in prompt
    assert "Critical Rules" in prompt


def test_the_deterministic_provider_is_the_default():
    """The default provider needs no configuration."""

    provider = build_provider("deterministic")

    assert provider.name == "deterministic"


def test_the_http_provider_needs_a_base_url(monkeypatch):
    """The http provider refuses to run without an endpoint."""

    monkeypatch.delenv("AGENCY_API_BASE", raising=False)

    with pytest.raises(ProviderError):
        build_provider("http")


def test_an_unknown_provider_is_rejected():
    """An unknown provider name is refused."""

    with pytest.raises(ProviderError):
        build_provider("telepathy")
