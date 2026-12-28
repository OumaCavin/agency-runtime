# Runbook: Production Incident Response

**Mode**: NEXUS-Micro | **Duration**: 1-5 days | **Phases**: 0, 1, 3, 4

## Scenario

Production is degraded and someone is paged. The pipeline compresses: discovery becomes triage, strategy becomes the remediation plan, build becomes the fix and hardening becomes the re-verification that earns the all clear. The foundation and launch phases are skipped on purpose, because nobody needs a new scaffold during an outage.

## Teams

| Team | Activation | Responsibility |
|------|------------|----------------|
| Response Team | always | Triage, remediation planning, the fix and the re-verification |
| Recovery Team | on demand | Infrastructure recovery when the environment itself is the fault |

## Phase Plan

| Phase | Focus | Core outputs |
|-------|-------|--------------|
| 0 | Discovery | User flows and data landscape for the degraded journey |
| 1 | Strategy | Task list, API contract and sprint plan scoped to the fix |
| 3 | Build | The remediation implementation and its verification verdicts |
| 4 | Hardening | Regression verdicts, benchmark report and the release verdict |

## Decision Points

| Decision | When | Decided by |
|----------|------|-----------|
| Roll back or repair | End of phase 1 | Agents Orchestrator with the response team |
| Resume traffic | End of phase 4 | Reality Checker, sole authority on the production gate |
