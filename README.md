# Agency Runtime

> Turn a roster of AI specialists into a coordinated, gated delivery pipeline.

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org)
[![JavaScript](https://img.shields.io/badge/JavaScript-ES2022-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)](https://developer.mozilla.org/en-US/docs/Web/JavaScript)
[![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)](https://developer.mozilla.org/en-US/docs/Web/HTML)
[![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white)](https://developer.mozilla.org/en-US/docs/Web/CSS)
[![Markdown](https://img.shields.io/badge/Markdown-000000?style=for-the-badge&logo=markdown&logoColor=white)](https://commonmark.org)
[![JSON](https://img.shields.io/badge/JSON-000000?style=for-the-badge&logo=json&logoColor=white)](https://www.json.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io)
[![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/features/actions)
[![Render](https://img.shields.io/badge/Render-46E3B3?style=for-the-badge&logo=render&logoColor=white)](https://render.com)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-159957?style=for-the-badge&logo=githubpages&logoColor=white)](https://pages.github.com)

[![Live dashboard](https://img.shields.io/badge/live%20dashboard-online-3ddc97?style=for-the-badge)](https://oumacavin.github.io/agency-runtime/)
[![Hosted preview](https://img.shields.io/badge/hosted%20preview-online-3ddc97?style=for-the-badge)](https://f3mpf20ft1sm8.space.mcode.io/)
[![Tests](https://img.shields.io/badge/tests-79%20passing-3ddc97?style=for-the-badge)](https://github.com/OumaCavin/agency-runtime/actions)
[![Dependencies](https://img.shields.io/badge/runtime%20dependencies-zero-f59e0b?style=for-the-badge)](https://github.com/OumaCavin/agency-runtime/blob/main/pyproject.toml)
[![License](https://img.shields.io/badge/license-MIT-3ddc97?style=for-the-badge)](LICENSE)

[![Deploy to Streamlit Cloud](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io)
[![Deploy to Render](https://img.shields.io/badge/deploy%20to%20Render-46E3B3?style=for-the-badge&logo=render&logoColor=white)](https://render.com/deploy?repo=https://github.com/OumaCavin/agency-runtime)

The Agency Runtime reads a corpus of agent definitions, assembles a crew from a
runbook roster, drives the work through a seven phase pipeline with quality
gates and handoffs between specialists, and writes out a reviewable package of
deliverables.

It is a working runtime, not a prompt collection. The pipeline holds the gates,
retries a rejected phase with the failure report, escalates when the retry
budget is exhausted, and produces the artefacts, the handoff documents, the
gate report and the execution trace of the run.

## Live deployments

| Surface | Address | What it runs | Availability |
|---------|---------|--------------|--------------|
| GitHub Pages | [oumacavin.github.io/agency-runtime](https://oumacavin.github.io/agency-runtime/) | The full dashboard, reading a baked run | Always on, rebuilt by CI on every push |
| Hosted preview | [f3mpf20ft1sm8.space.mcode.io](https://f3mpf20ft1sm8.space.mcode.io/) | The same build on the platform hosting | Always on |
| Streamlit Community Cloud | [Deploy the app](https://share.streamlit.io) | The live engine in a native Streamlit front end | Free tier, the app sleeps after twelve hours of inactivity |
| Render | [Deploy the service](https://render.com/deploy?repo=https://github.com/OumaCavin/agency-runtime) | The live engine, its API and its dashboard | Free tier, the service spins down after fifteen minutes |

The two always-on surfaces serve a static build of the interface, so they open
instantly and never show a sleeping banner. The two live deployments run the
engine itself. A free tier that sleeps is a property of the platform, not of
the application, so the always-on link is the one to put in a demo.

The hosted preview and the GitHub Pages build are produced from the same
source and the same build script, so they cannot drift apart:

```bash
python3 scripts/build-demo-site.py   # writes site/
```

## Screenshots

| The dashboard | Roster search |
|---|---|
| ![The dashboard](docs/screenshots/01-dashboard.png) | ![Filtering the roster](docs/screenshots/02-roster-filter.png) |

| A delivery scenario | Its phase plan |
|---|---|
| ![Assembling a crew](docs/screenshots/03-scenario-crew.png) | ![The phase plan](docs/screenshots/04-phase-plan.png) |

| A pipeline run | The full run |
|---|---|
| ![Running the pipeline](docs/screenshots/05-pipeline-run.png) | ![The whole run](docs/screenshots/06-pipeline-run-full.png) |

| Inspecting an artefact | On a phone |
|---|---|
| ![The artefact viewer](docs/screenshots/07-artefact-viewer.png) | ![The mobile layout](docs/screenshots/08-mobile.png) |

| The JSON API | The static build |
|---|---|
| ![The API](docs/screenshots/09-api.png) | ![The static demo](docs/screenshots/10-static-demo.png) |

The images are produced by `scripts/capture-screenshots.py`, which starts the
dashboard in process, drives it with a headless browser and fails the build
when the application logs a console error or drops a request. A scheduled
workflow refreshes them, so a broken build cannot sit in the repository next
to a screenshot that still looks fine.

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

On a managed platform the service takes its interface and port from the
environment, so the same command binds every interface on the port the
platform assigns:

```bash
AGENCY_HOST=0.0.0.0 PORT=8000 agency serve
```

## Deployments

### GitHub Pages

The Pages workflow builds the static demo and publishes it on every push to
`main`. It is configured in [.github/workflows/pages.yml](.github/workflows/pages.yml)
and needs no secrets beyond the repository itself.

### Streamlit Community Cloud

The repository carries a native Streamlit front end in
[streamlit_app.py](streamlit_app.py), which loads the same corpus, assembles
the same crews, runs the same pipeline and offers the run package for
download. [requirements.txt](requirements.txt) installs the package and
Streamlit together.

To publish it, open [share.streamlit.io](https://share.streamlit.io), choose
**Deploy an app**, pick **OumaCavin/agency-runtime** and accept the defaults.
The file is `streamlit_app.py`, the repository is the repository, and the
branch is `main`. Every push to `main` redeploys the app. The front end is
optional: the package itself still has no third party dependency, which is why
Streamlit is only listed in `requirements.txt`.

### Render

[render.yaml](render.yaml) is a Render blueprint for the live engine rather
than the Streamlit front end. It installs the package, starts the API and the
dashboard with `agency serve`, binds every interface through `AGENCY_HOST` and
lets Render assign the port. The health check is `/api/health`. Connect the
repository to Render and the blueprint is picked up automatically, and every
push redeploys the service.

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
| `AGENCY_HOST` | Interface the dashboard binds | `127.0.0.1` |
| `AGENCY_PORT`, `PORT` | Port the dashboard binds | `8765` |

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
interface and the HTTP API. Two more cover the Streamlit front end and are
skipped when Streamlit is not installed.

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
streamlit_app.py             the optional Streamlit front end
render.yaml                  the Render blueprint for the live engine
scripts/                     corpus validation, commit and language checks, the demo,
                             the static site builder, the screenshot capture
tests/                       the test suite
examples/                    a recorded run of the pipeline
docs/screenshots/            the captured dashboard
```

## License

MIT, Copyright (c) 2026 Cavin Otieno. See [LICENSE](LICENSE) and
[NOTICE](NOTICE) for the attribution of the upstream project that inspired
this design.
