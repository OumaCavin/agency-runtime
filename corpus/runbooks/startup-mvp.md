# Runbook: Startup MVP Build

**Mode**: NEXUS-Sprint | **Duration**: 4-6 weeks | **Phases**: 0-6

## Scenario

An idea needs to become a live product with real users. Speed matters, but a rushed release that fails verification costs more than a week of discipline. The crew is split so that the people who build are never the people who approve.

## Teams

| Team | Activation | Responsibility |
|------|------------|----------------|
| Core Team | always | Pipeline control, specification, architecture, implementation and verification across every phase |
| Growth Team | phase 5 and later | Acquisition, content and campaign work once there is something to launch |
| Support Team | on demand | Design polish and infrastructure readiness when the phase asks for them |

## Phase Plan

| Phase | Focus | Core outputs |
|-------|-------|--------------|
| 0 | Discovery | User flows, data landscape audit, opportunity framing |
| 1 | Strategy | Task list, API contract, brand guidelines, sprint plan |
| 2 | Foundation | Delivery pipeline, application skeleton, data model |
| 3 | Build | Feature and API implementation, verification verdicts |
| 4 | Hardening | Regression verdicts, benchmark report, release verdict, brand audit |
| 5 | Launch | Release record, launch content, campaign plan, monitoring plan |
| 6 | Operate | Operating review, iteration plan, executive summary |

## Decision Points

| Decision | When | Decided by |
|----------|------|-----------|
| Continue or descope | End of phase 1 | Agents Orchestrator on the architecture gate verdict |
| Ship or hold | End of phase 4 | Reality Checker, sole authority on the production gate |
| Invest or hold | End of phase 6 | Executive Summary Generator on the operating review |
