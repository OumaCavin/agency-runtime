# Agency Runtime

> Turn a roster of AI specialists into a coordinated, gated delivery pipeline.

The Agency Runtime reads a corpus of agent definitions, assembles a crew from
a runbook roster, drives the work through a seven phase pipeline with quality
gates and handoffs between specialists, and writes out a reviewable package of
deliverables.

It is a working runtime, not a prompt collection. The pipeline holds the gates,
retries a rejected phase with the failure report, escalates when the retry
budget is exhausted, and produces the artefacts, the handoff documents, the
gate report and the execution trace of the run.

![Pipeline](https://img.shields.io/badge/pipeline-7%20phases-5b8cff) ![Tests](https://img.shields.io/badge/tests-79%20passing-3ddc97) ![Dependencies](https://img.shields.io/badge/dependencies-zero-f59e0b)

## Why this exists

The [agency-agents](https://github.com/OumaCavin/agency-agents) project is a
catalogue of specialist AI agent definitions, together with a deployment
doctrine for running them together: a phase pipeline, quality gates between
the phases, runbooks that describe which specialists work in which phase, and
handoff templates that carry context between them.

What it does not have is an engine. The doctrine is written down, but nothing
executes it. This project is that engine: a runtime that takes the same
concepts and makes them real.

- The catalogue becomes a loader that validates the roster before anything runs.
- The runbook rosters become a team builder with activation rules.
- The phase pipeline becomes an engine with gates, retries and escalation.
- The handoff templates become a protocol that carries structured context.
- The deliverables become files on disk, with a brief, a gate report and a trace.

The analysis of the upstream project, and a mapping of each concept to its
implementation here, is in [UPSTREAM-NOTES.md](UPSTREAM-NOTES.md).

## Quick start

The runtime has no runtime dependencies. Python 3.9 or newer is enough.

```bash
git clone https://github.com/OumaCavin/agency-runtime.git
cd agency-runtime
python3 -m agency_runtime validate
python3 -m agency_runtime run startup-mvp --project "My Project"
```

To install it as a command:

```bash
pip install -e .
agency validate
agency run startup-mvp --project "My Project"
```

To open the dashboard:

```bash
agency serve --port 8765
```

Then open <http://127.0.0.1:8765>.

## What a run produces

```console
$ agency run startup-mvp --project "Kisumu Health Access Platform"

Agency Runtime - run completed

Project  : Kisumu Health Access Platform
Runbook  : startup-mvp (NEXUS-Sprint)
Crew     : 18 specialist(s)
Phases   : 7 run, 7 passed
Artefacts: 27
Package  : .agency-runtime/runs/kisumu-health-access-platform-startup-mvp-...

  Phase 0 Intelligence and Discovery: passed (gate pass)
  Phase 1 Strategy and Architecture: passed (gate pass)
  Phase 2 Foundation and Scaffolding: passed (gate pass)
  Phase 3 Build and Iterate: passed (gate pass)
  Phase 4 Quality and Hardening: passed (gate pass)
  Phase 5 Launch and Growth: passed (gate pass)
  Phase 6 Operate and Evolve: passed (gate pass)
```

The package on disk is the deliverable of the run:

```text
package/
  project-brief.md      the executive brief: status, decision, phases, crew
  quality-gates.md      every gate, every criterion, every verdict
  trace.md              the chronological execution trace
  run.json              the machine readable run state
  manifest.md           the index of the package
  artifacts/            one file per artefact, named by its id
  handoffs/             one handoff document per specialist boundary
```

## How it works

```text
corpus/                 the agents, the divisions, the phases, the runbooks
  agents/<division>/*.md
  divisions.json
  playbooks/phase-*.json
  runbooks.json
      |
      v
catalogue        parses and validates the roster
      |
      v
team builder     resolves the roster into an activated crew
      |
      v
phase engine     runs the phases, holds the gates, escalates on failure
      |
      v
deliverables     writes the brief, the gate report, the trace, the artefacts
```

### The pipeline

| Phase | Name | Focus | Gate |
|-------|------|-------|------|
| 0 | Intelligence and Discovery | Understand the landscape before committing resources | Discovery Gate |
| 1 | Strategy and Architecture | Turn the need into tasks, contracts, tokens and a plan | Architecture Gate |
| 2 | Foundation and Scaffolding | Stand up the pipeline, the skeleton and the data model | Foundation Gate |
| 3 | Build and Iterate | Implement the backlog inside a verification loop | Feature Gate |
| 4 | Quality and Hardening | Prove the release and let the reality checker decide | Production Gate |
| 5 | Launch and Growth | Release, open the channels, watch the first signals | Launch Gate |
| 6 | Operate and Evolve | Review the signals, plan the iteration, brief the stakeholders | Operate Gate |

A phase does not advance until its gate passes. A gate that fails sends the
phase back with the failure report attached, up to three attempts. When the
budget is exhausted the run stops with an escalation record that names the
blocking criteria and the three options for the owner: fix, descope, or
accept with risk.

### Activation rules

A runbook roster is split into teams, and each team has a rule that decides
when it may act:

| Rule | Meaning |
|------|---------|
| `always` | The team is present in every phase that calls on it |
| `phase` with a `from` number | The team joins from that phase onward |
| `on-demand` | The team only acts where the playbook marks it optional |

A gate criterion whose artefact no activated team member produces is skipped
rather than failed, because a gate should never block on work nobody was
asked to do.

## The corpus

An agent definition is markdown with a frontmatter block:

```markdown
---
name: Backend Architect
description: Designs APIs, data models and service boundaries that stay correct under concurrency, failure and growth.
color: "#1d4ed8"
emoji: "🏗️"
vibe: Design for the failure you will actually have, not the one that is easy to draw.
author: Cavin Otieno <cavin.otieno012@gmail.com>
division: engineering
---

# Backend Architect Agent

...identity, mission, critical rules, deliverables, communication style...
```

The runtime reads the body, not only the frontmatter. The mission, the rules,
the deliverables and the communication style are parsed out of the markdown
sections and used to compose the artefacts, so a definition that says
something different produces a different artefact.

The shipped corpus holds eighteen specialists across eight divisions:

| Division | Specialists |
|----------|-------------|
| Engineering | Frontend Developer, Backend Architect, DevOps Automator |
| Design | UX Architect, UI Designer, Brand Guardian |
| Product | Sprint Prioritizer |
| Project Management | Senior Project Manager |
| Testing | Evidence Collector, Reality Checker, Performance Benchmarker |
| Marketing | Growth Hacker, Content Creator, Social Media Strategist |
| Support | Analytics Reporter, Executive Summary Generator, Infrastructure Maintainer |
| Specialized | Agents Orchestrator |

## Command line

```text
agency validate                          check that the corpus is coherent
agency catalog list [--division D]       browse the roster
agency catalog list --search idempotent  search the roster
agency catalog show <slug>               read one definition
agency phases                            list the phases and their gates
agency team build <runbook>              assemble and preview a crew
agency run <runbook> --project "Name"    execute a pipeline
agency serve [--host H] [--port P]       start the API and the dashboard
```

Every command accepts `--json` for machine readable output.

## HTTP API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/health` | Liveness probe |
| GET | `/api/catalog` | Catalogue summary |
| GET | `/api/divisions` | Every division with its metadata |
| GET | `/api/agents` | The roster, filterable by `division` and `q` |
| GET | `/api/agents/<slug>` | One specialist definition |
| GET | `/api/playbooks` | Every phase with its gate |
| GET | `/api/runbooks` | Every runbook |
| GET | `/api/runbooks/<slug>` | A runbook with its crew and phase plan |
| GET | `/api/runs` | Every run this process produced |
| GET | `/api/runs/<id>` | The state of one run |
| GET | `/api/runs/<id>/artifacts/<artifact>` | One artefact of a run |
| POST | `/api/runs` | Start a run, body: `{"runbook": "...", "project": "..."}` |

## Providers

The default provider is deterministic: it composes each artefact from the
specialist definition, the phase context and the upstream artefacts. Runs are
reproducible, the test suite runs without a network, and the pipeline can be
demonstrated on any machine.

To drive the work with a real model, use the HTTP provider, which speaks the
OpenAI compatible chat completion protocol:

```bash
export AGENCY_API_BASE=https://api.example.com/v1
export AGENCY_API_KEY=your-key
export AGENCY_MODEL=your-model
agency run startup-mvp --project "My Project" --provider http
```

## Configuration

| Variable | Meaning | Default |
|----------|---------|---------|
| `AGENCY_CORPUS_DIR` | Where the corpus lives | The bundled `corpus/` |
| `AGENCY_RUNS_DIR` | Where run packages are written | `.agency-runtime/runs` |
| `AGENCY_PROVIDER` | `deterministic` or `http` | `deterministic` |
| `AGENCY_API_BASE` | Endpoint for the HTTP provider | none |
| `AGENCY_API_KEY` | Credential for the HTTP provider | none |
| `AGENCY_MODEL` | Model for the HTTP provider | none |

## Development

```bash
make install     install the package in editable mode
make test        run the test suite
make validate    validate the corpus
make lint        compile every source file
make demo        run a full pipeline and write the package
make check       lint, validate and test
```

The test suite holds seventy nine tests covering the catalogue, the team
builder, the engine, the providers, the deliverables, the command line
interface and the HTTP API.

## Project layout

```text
corpus/                      the agent roster, the divisions, the phases, the runbooks
src/agency_runtime/
  catalog/                   parsing and validation of the corpus
  team/                      roster resolution and activation
  orchestrator/              the phase engine, the handoff protocol, the providers
  deliverables/              the package writer and the renderers
  server/                    the JSON API and the dashboard
  cli.py                     the command line interface
scripts/                     corpus validation, commit and language checks, the demo
tests/                       the test suite
examples/                    a recorded run of the pipeline
```

## License

MIT, Copyright (c) 2026 Cavin Otieno. See [LICENSE](LICENSE) and
[NOTICE](NOTICE) for the attribution of the upstream project that inspired
this design.
