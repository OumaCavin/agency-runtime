# Recorded run: Startup MVP Build

**Runbook**: startup-mvp (NEXUS-Sprint) | **Project**: Agency Runtime Demonstration
**Result**: completed, 7 of 7 gates passed, 27 artefacts, 27 handoffs.

This directory is the output of a real execution of the pipeline. Nothing in
it was written by hand.

## What to look at

**The brief** in `project-brief.md` is the document a stakeholder
receives. It states the status, the decision, what each phase produced and
who was on the crew.

**The gate report** in `quality-gates.md` shows the mechanism at
work. Every criterion of every gate is listed with its result. In the
production gate you can see the release verdict checked from two sides: the
positive verdict must be present, and the blocking verdict must be absent.

**The trace** in `trace.md` shows the crew assembly, then each
phase with the specialists who ran, the handoffs that were opened and the
verdict of each gate attempt.

**The run state** in `run.json` is the same run as data: the
artefact metadata, the handoffs, the gate history and the team.

## The artefacts

| Artefact | Produced by | Phase |
|----------|-------------|-------|
| `phase-1.task-list.md` | Senior Project Manager | Strategy and Architecture |
| `phase-4.release-verdict.md` | Reality Checker | Quality and Hardening |
| `phase-6.executive-summary.md` | Executive Summary Generator | Operate and Evolve |

Each artefact is composed from the specialist definition and the context of
the run, and it follows the same nine section layout. The release verdict
carries the `VERDICT` line that the production gate checks, and the
executive summary carries the `Decision` line that the operate gate
checks.

## The handoffs

| Handoff | Boundary |
|---------|----------|
| `001-agents-orchestrator-to-agents-orchestrator.md` | The pipeline controller opening the discovery phase |
| `005-agents-orchestrator-to-project-manager-senior.md` | The task list request, with the upstream artefacts listed |
| `018-agents-orchestrator-to-testing-reality-checker.md` | The release verdict request, carrying the entire upstream context |

Every handoff carries the metadata, the context, the deliverable request with
its acceptance criteria, and the quality expectations. None of it is typed by
hand, which is the point: a specialist cannot be handed a task without the
context.
