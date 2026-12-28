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
[![Streamlit app](https://img.shields.io/badge/streamlit%20app-live-ff4b4b?style=for-the-badge)](https://agency-runtime.streamlit.app/)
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
| Streamlit Community Cloud | [agency-runtime.streamlit.app](https://agency-runtime.streamlit.app/) | The live engine in a native Streamlit front end | Free tier, the app sleeps after twelve hours of inactivity |
| Render | [Deploy the service](https://render.com/deploy?repo=https://github.com/OumaCavin/agency-runtime) | The live engine, its API and its dashboard | Free tier, the service spins down after fifteen minutes |

The GitHub Pages build serves a static build of the interface, so it opens
instantly and never shows a sleeping banner. The Streamlit app and the Render
service run the engine itself. A free tier that sleeps is a property of the
platform, not of the application, so the always-on link is the one to put in
a demo.

The GitHub Pages build is produced by one script from a real run of the
pipeline, so the published site and the live application cannot drift apart:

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

## Architecture diagrams

Every diagram lives as a raw Mermaid file under
[docs/diagrams](docs/diagrams), so GitHub renders the file itself. The copies
in this file are embedded from those files by
[scripts/embed-diagrams.py](scripts/embed-diagrams.py), so the two cannot
drift apart, and the continuous integration fails when they do.

| Diagram | File | Shows |
|---------|------|-------|
| System context | [system-context.mmd](docs/diagrams/system-context.mmd) | The operator, the three interfaces, the engine, the corpus and the package |
| Layered architecture | [layered-architecture.mmd](docs/diagrams/layered-architecture.mmd) | The five layers and the direction of the dependencies |
| Runtime pipeline | [runtime-pipeline.mmd](docs/diagrams/runtime-pipeline.mmd) | The corpus, the catalogue, the team builder, the engine and the deliverables |
| Phase flow | [pipeline-flow.mmd](docs/diagrams/pipeline-flow.mmd) | The phase loop, the gate, the retry budget and the escalation |
| Gate evaluation | [gate-evaluation.mmd](docs/diagrams/gate-evaluation.mmd) | The seven criterion kinds and the pass, fail and skip outcomes |
| Gate failure policy | [gate-failure-policy.mmd](docs/diagrams/gate-failure-policy.mmd) | The upstream rule for a failed gate, retried three times |
| Handoff sequence | [handoff-sequence.mmd](docs/diagrams/handoff-sequence.mmd) | One phase from the orchestrator to the provider and the gate |
| Team builder | [team-builder.mmd](docs/diagrams/team-builder.mmd) | The three activation rules and the intersection that forms a crew |
| Run data flow | [run-data-flow.mmd](docs/diagrams/run-data-flow.mmd) | The data flow of one run, from the runbook to the package |
| Run package | [run-package.mmd](docs/diagrams/run-package.mmd) | Every file the package writer produces |
| Provider abstraction | [provider-abstraction.mmd](docs/diagrams/provider-abstraction.mmd) | The provider contract and its two implementations |
| Dashboard architecture | [dashboard-architecture.mmd](docs/diagrams/dashboard-architecture.mmd) | The store abstraction, the panels and the markdown renderer |
| Deployment topology | [deployment-topology.mmd](docs/diagrams/deployment-topology.mmd) | The pipelines and the four deployment surfaces |
| Repository layout | [repository-layout.mmd](docs/diagrams/repository-layout.mmd) | The modules of the repository and what each one holds |

The deployment topology that the workflows produce:

<!-- mermaid:run-package.mmd -->

`mermaid
flowchart TD
  pkg["Run package"] --> brief["project-brief.md<br/>the executive brief"]
  pkg --> gates["quality-gates.md<br/>every gate, criterion and verdict"]
  pkg --> trace["trace.md<br/>the chronological execution trace"]
  pkg --> state["run.json<br/>the machine readable run state"]
  pkg --> manifest["manifest.md<br/>the index of the package"]
  pkg --> artefacts["artifacts/<br/>one file per artefact, named by id"]
  pkg --> handoffs["handoffs/<br/>one document per specialist boundary"]
`

```mermaid
flowchart TD
  pkg["Run package"] --> brief["project-brief.md<br/>the executive brief"]
  pkg --> gates["quality-gates.md<br/>every gate, criterion and verdict"]
  pkg --> trace["trace.md<br/>the chronological execution trace"]
  pkg --> state["run.json<br/>the machine readable run state"]
  pkg --> manifest["manifest.md<br/>the index of the package"]
  pkg --> artefacts["artifacts/<br/>one file per artefact, named by id"]
  pkg --> handoffs["handoffs/<br/>one document per specialist boundary"]
```

`

`

And the phase loop that every run walks through:

<!-- mermaid:runtime-pipeline.mmd -->

`mermaid
flowchart TD
  corpus["corpus/<br/>the agents, the divisions, the phases, the runbooks"] --> catalogue["Catalogue<br/>parses and validates the roster"]
  catalogue --> builder["Team builder<br/>resolves the roster into an activated crew"]
  builder --> engine["Phase engine<br/>runs the phases, holds the gates,<br/>escalates on failure"]
  engine --> deliverables["Deliverables<br/>writes the brief, the gate report,<br/>the trace, the artefacts"]
`

```mermaid
flowchart TD
  corpus["corpus/<br/>the agents, the divisions, the phases, the runbooks"] --> catalogue["Catalogue<br/>parses and validates the roster"]
  catalogue --> builder["Team builder<br/>resolves the roster into an activated crew"]
  builder --> engine["Phase engine<br/>runs the phases, holds the gates,<br/>escalates on failure"]
  engine --> deliverables["Deliverables<br/>writes the brief, the gate report,<br/>the trace, the artefacts"]
```

`

`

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

The live app is at
**[agency-runtime.streamlit.app](https://agency-runtime.streamlit.app/)**.
The repository carries a native Streamlit front end in
[streamlit_app.py](streamlit_app.py), which loads the same corpus, assembles
the same crews, runs the same pipeline and offers the run package for
download. [requirements.txt](requirements.txt) installs the package and
Streamlit together.

To publish it, open [share.streamlit.io](https://share.streamlit.io), choose
**Deploy an app**, pick **OumaCavin/agency-runtime** and accept the defaults.
The main file path is `streamlit_app.py`, the requirements file path is
`requirements.txt`, the branch is `main`, and every push to `main`
redeploys the app. The front end is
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

<!-- mermaid:repository-layout.mmd -->

`mermaid
flowchart TD
  root["agency-runtime"] --> corpus["corpus/"]
  corpus --> agents["agents/division/slug.md"]
  corpus --> divisions["divisions.json"]
  corpus --> playbooks["playbooks/phase-n.json"]
  corpus --> runbooks["runbooks.json"]

  root --> src["src/agency_runtime/"]
  src --> catalog["catalog/"]
  src --> team["team/"]
  src --> orchestrator["orchestrator/"]
  src --> deliverables["deliverables/"]
  src --> server["server/"]
  src --> cli["cli.py"]

  root --> streamlitapp["streamlit_app.py"]
  root --> renderfile["render.yaml"]
  root --> scripts["scripts/"]
  root --> tests["tests/"]
  root --> examples["examples/"]
  root --> docs["docs/"]
  docs --> diagrams["docs/diagrams/"]
`

```mermaid
flowchart TD
  root["agency-runtime"] --> corpus["corpus/"]
  corpus --> agents["agents/division/slug.md"]
  corpus --> divisions["divisions.json"]
  corpus --> playbooks["playbooks/phase-n.json"]
  corpus --> runbooks["runbooks.json"]

  root --> src["src/agency_runtime/"]
  src --> catalog["catalog/"]
  src --> team["team/"]
  src --> orchestrator["orchestrator/"]
  src --> deliverables["deliverables/"]
  src --> server["server/"]
  src --> cli["cli.py"]

  root --> streamlitapp["streamlit_app.py"]
  root --> renderfile["render.yaml"]
  root --> scripts["scripts/"]
  root --> tests["tests/"]
  root --> examples["examples/"]
  root --> docs["docs/"]
  docs --> diagrams["docs/diagrams/"]
```

`

`

## How it works

<!-- mermaid:deployment-topology.mmd -->

`mermaid
flowchart TB
  repo["GitHub repository<br/>OumaCavin/agency-runtime"]

  repo --> ciwf["CI workflow"]
  repo --> pageswf["Pages workflow"]
  repo --> shotswf["Screenshots workflow"]

  ciwf --> checks["Corpus validation, repository check,<br/>79 tests on Python 3.9 to 3.12,<br/>commit message and author check"]
  pageswf --> build["scripts/build-demo-site.py"]
  build --> site["site/<br/>the static demo"]
  site --> pages["GitHub Pages<br/>oumacavin.github.io/agency-runtime"]

  shotswf --> capture["scripts/capture-screenshots.py"]
  capture --> gallery["docs/screenshots/"]

  repo --> streamlit["Streamlit Community Cloud<br/>agency-runtime.streamlit.app"]
  repo --> render["Render blueprint<br/>render.yaml"]
  render --> service["Live API and dashboard<br/>agency serve"]
`

```mermaid
flowchart TB
  repo["GitHub repository<br/>OumaCavin/agency-runtime"]

  repo --> ciwf["CI workflow"]
  repo --> pageswf["Pages workflow"]
  repo --> shotswf["Screenshots workflow"]

  ciwf --> checks["Corpus validation, repository check,<br/>79 tests on Python 3.9 to 3.12,<br/>commit message and author check"]
  pageswf --> build["scripts/build-demo-site.py"]
  build --> site["site/<br/>the static demo"]
  site --> pages["GitHub Pages<br/>oumacavin.github.io/agency-runtime"]

  shotswf --> capture["scripts/capture-screenshots.py"]
  capture --> gallery["docs/screenshots/"]

  repo --> streamlit["Streamlit Community Cloud<br/>agency-runtime.streamlit.app"]
  repo --> render["Render blueprint<br/>render.yaml"]
  render --> service["Live API and dashboard<br/>agency serve"]
```

`

`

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

<!-- mermaid:pipeline-flow.mmd -->

`mermaid
flowchart TD
  start["Runbook selected"] --> crew["Crew resolved"]
  crew --> phase{"Next phase of the runbook"}
  phase -->|yes| produce["Every activated specialist produces its artefact"]
  phase -->|no| write["Run package written"]
  produce --> gate["Quality gate evaluated against the artefacts"]
  gate --> verdict{"Gate verdict"}
  verdict -->|pass| record["Phase recorded as passed"]
  record --> phase
  verdict -->|fail| attempts{"Attempts left in the retry budget"}
  attempts -->|yes| feedback["Failure report attached to the request"]
  feedback --> produce
  attempts -->|no| escalate["Escalation raised to the owner"]
  escalate --> owner["Owner decides: fix, descope, or accept with risk"]
  owner --> stop["Run stops"]
`

```mermaid
flowchart TD
  start["Runbook selected"] --> crew["Crew resolved"]
  crew --> phase{"Next phase of the runbook"}
  phase -->|yes| produce["Every activated specialist produces its artefact"]
  phase -->|no| write["Run package written"]
  produce --> gate["Quality gate evaluated against the artefacts"]
  gate --> verdict{"Gate verdict"}
  verdict -->|pass| record["Phase recorded as passed"]
  record --> phase
  verdict -->|fail| attempts{"Attempts left in the retry budget"}
  attempts -->|yes| feedback["Failure report attached to the request"]
  feedback --> produce
  attempts -->|no| escalate["Escalation raised to the owner"]
  escalate --> owner["Owner decides: fix, descope, or accept with risk"]
  owner --> stop["Run stops"]
```

`

`

## License

MIT, Copyright (c) 2026 Cavin Otieno. See [LICENSE](LICENSE) and
[NOTICE](NOTICE) for the attribution of the upstream project that inspired
this design.
