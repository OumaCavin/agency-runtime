# Examples

This folder holds the output of a real run of the pipeline, recorded so that
the behaviour of the runtime can be inspected without running it.

## startup-mvp-run

A complete run of the `startup-mvp` runbook: eighteen specialists,
seven phases, seven quality gates, twenty seven artefacts and twenty seven
handoffs.

| File | What it shows |
|------|---------------|
| `project-brief.md` | The executive brief: status, decision, phase summary, crew |
| `quality-gates.md` | Every gate, every criterion and every verdict |
| `trace.md` | The chronological execution trace and the handoff log |
| `run.json` | The complete machine readable run state |
| `artifacts/` | Three representative artefacts, one per stage of the pipeline |
| `handoffs/` | Three handoff documents, from the first phase to the release verdict |

Regenerate it with:

    make demo

The command writes the full package to `.agency-runtime/demo`, which
holds all twenty seven artefacts and all twenty seven handoffs. This folder
holds a representative selection so the repository stays readable.
