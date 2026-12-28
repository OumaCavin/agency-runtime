# Architecture

This document describes how the Agency Runtime is put together and why each
layer exists. For the analysis of the project the runtime is modelled on,
see [UPSTREAM-NOTES.md](UPSTREAM-NOTES.md).

<!-- mermaid:system-context.mmd -->

`mermaid
flowchart LR
  operator["Operator"] --> dashboard["Dashboard<br/>HTML, CSS, JavaScript"]
  operator --> cli["Command line<br/>agency"]
  operator --> streamlit["Streamlit front end<br/>streamlit_app.py"]

  dashboard --> api["JSON API<br/>server/app.py"]
  api --> engine["Runtime engine<br/>orchestrator"]
  cli --> engine
  streamlit --> engine

  engine --> corpus["Corpus<br/>agents, divisions, playbooks, runbooks"]
  engine --> provider["Provider<br/>deterministic or HTTP"]
  provider --> model["OpenAI compatible<br/>chat completion endpoint"]
  engine --> pkg["Run package<br/>brief, gate report, trace, artefacts, handoffs"]

  classDef store fill:#1f2937,stroke:#60a5fa,color:#e5e7eb
  classDef engineBox fill:#312e81,stroke:#818cf8,color:#e5e7eb
  class corpus,pkg store
  class engine,provider engineBox
`

```mermaid
flowchart LR
  operator["Operator"] --> dashboard["Dashboard<br/>HTML, CSS, JavaScript"]
  operator --> cli["Command line<br/>agency"]
  operator --> streamlit["Streamlit front end<br/>streamlit_app.py"]

  dashboard --> api["JSON API<br/>server/app.py"]
  api --> engine["Runtime engine<br/>orchestrator"]
  cli --> engine
  streamlit --> engine

  engine --> corpus["Corpus<br/>agents, divisions, playbooks, runbooks"]
  engine --> provider["Provider<br/>deterministic or HTTP"]
  provider --> model["OpenAI compatible<br/>chat completion endpoint"]
  engine --> pkg["Run package<br/>brief, gate report, trace, artefacts, handoffs"]

  classDef store fill:#1f2937,stroke:#60a5fa,color:#e5e7eb
  classDef engineBox fill:#312e81,stroke:#818cf8,color:#e5e7eb
  class corpus,pkg store
  class engine,provider engineBox
```

`

`

## Layers

The runtime is five layers, each depending only on the ones below it.

| Layer | Package | Responsibility |
|-------|---------|----------------|
| Catalogue | `agency_runtime.catalog` | Parse the corpus and prove it is coherent |
| Team | `agency_runtime.team` | Resolve a roster into an activated crew |
| Orchestration | `agency_runtime.orchestrator` | Run the phases, hold the gates, escalate |
| Deliverables | `agency_runtime.deliverables` | Write the reviewable package |
| Interface | `agency_runtime.cli`, `agency_runtime.server` | Command line, JSON API and dashboard |

The catalogue never imports from the orchestration layer. The orchestration
layer never imports from the interface layer. That is what keeps the engine
testable without a server and the server testable without a pipeline.

<!-- mermaid:layered-architecture.mmd -->

`mermaid
flowchart TB
  subgraph interface["Interface layer"]
    cmd["cli.py"]
    api["server/app.py"]
    static["server/static"]
    stapp["streamlit_app.py"]
  end

  subgraph deliverables["Deliverables layer"]
    writer["deliverables/pipeline.py"]
    render["deliverables/renderers.py"]
  end

  subgraph orchestration["Orchestration layer"]
    engine["orchestrator/engine.py"]
    handoff["orchestrator/handoff.py"]
    providers["orchestrator/providers.py"]
  end

  subgraph team["Team layer"]
    builder["team/builder.py"]
  end

  subgraph catalogue["Catalogue layer"]
    loader["catalog/loader.py"]
    models["catalog/models.py"]
    frontmatter["catalog/frontmatter.py"]
  end

  corpus["corpus/ on disk"]

  interface --> deliverables
  interface --> orchestration
  deliverables --> orchestration
  orchestration --> team
  orchestration --> catalogue
  team --> catalogue
  catalogue --> corpus
`

```mermaid
flowchart TB
  subgraph interface["Interface layer"]
    cmd["cli.py"]
    api["server/app.py"]
    static["server/static"]
    stapp["streamlit_app.py"]
  end

  subgraph deliverables["Deliverables layer"]
    writer["deliverables/pipeline.py"]
    render["deliverables/renderers.py"]
  end

  subgraph orchestration["Orchestration layer"]
    engine["orchestrator/engine.py"]
    handoff["orchestrator/handoff.py"]
    providers["orchestrator/providers.py"]
  end

  subgraph team["Team layer"]
    builder["team/builder.py"]
  end

  subgraph catalogue["Catalogue layer"]
    loader["catalog/loader.py"]
    models["catalog/models.py"]
    frontmatter["catalog/frontmatter.py"]
  end

  corpus["corpus/ on disk"]

  interface --> deliverables
  interface --> orchestration
  deliverables --> orchestration
  orchestration --> team
  orchestration --> catalogue
  team --> catalogue
  catalogue --> corpus
```

`

`

## The catalogue layer

### Frontmatter

`catalog/frontmatter.py` implements a deliberately narrow subset of
YAML: a flat mapping of scalar keys to single line values, optionally quoted.
Anything richer raises an error rather than being half parsed, because a
mis-parsed roster is worse than a loud failure.

### Agent definitions

`catalog/models.py` holds the `Agent` dataclass and the
section parser. The parser splits the body on level two headings and collects
the bullets of each section. The `Agent` object then exposes the
mission, the rules, the deliverables and the communication style as
properties.

This matters because the runtime does not treat the body as decoration. The
deterministic provider composes each artefact out of these lists, so a
definition that says something different produces a different artefact.

### The loader

`catalog/loader.py` loads the corpus and validates it. The checks
are the upstream check scripts, moved to the front door:

- every division directory is declared in `divisions.json` and the
  other way round,
- every agent definition carries the required frontmatter keys and agrees
  with the directory it lives in,
- every playbook references agents that exist,
- every declared artefact has a producer, and that producer is active or
  optional in the same phase,
- every gate criterion points at an artefact the phase declares,
- every runbook selects phases that exist and references agents that exist,
- no agent slug is duplicated.

A corpus that fails any of these checks never reaches the engine.

## The team layer

`team/builder.py` turns a runbook roster into a crew and answers
the question that the roster is really asking: **when may this group act?**

| Activation | Rule |
|------------|------|
| `always` | Permitted in every phase that calls on the specialist |
| `phase` with a `from` | Permitted from that phase onward |
| `on-demand` | Permitted only where the playbook lists the specialist as optional |

`Team.members_for_phase(phase, playbook)` intersects three sets:
the specialists the playbook calls on, the specialists the roster appointed,
and the specialists whose activation rule permits the phase. The order of the
roster is preserved, so the order of work is deterministic.

<!-- mermaid:team-builder.mmd -->

`mermaid
flowchart LR
  roster["Roster groups"] --> rule{"Activation rule"}
  rule -->|always| always["Active in every phase"]
  rule -->|phase from N| later["Active from phase N onward"]
  rule -->|on-demand| optional["Active only where the playbook marks the specialist optional"]

  playbook["Playbook active and on-demand list"] --> meet["Intersection of three sets"]
  appointed["Specialists the roster appointed"] --> meet
  always --> meet
  later --> meet
  optional --> meet

  meet --> members["Members for the phase, in roster order"]
  members --> order["Deterministic order of work"]
`

```mermaid
flowchart LR
  roster["Roster groups"] --> rule{"Activation rule"}
  rule -->|always| always["Active in every phase"]
  rule -->|phase from N| later["Active from phase N onward"]
  rule -->|on-demand| optional["Active only where the playbook marks the specialist optional"]

  playbook["Playbook active and on-demand list"] --> meet["Intersection of three sets"]
  appointed["Specialists the roster appointed"] --> meet
  always --> meet
  later --> meet
  optional --> meet

  meet --> members["Members for the phase, in roster order"]
  members --> order["Deterministic order of work"]
```

`

`

## The orchestration layer

### The engine

`orchestrator/engine.py` runs the pipeline. For each phase of the
runbook it:

1. resolves the activated crew for the phase,
2. opens a handoff for each activated specialist,
3. asks the provider for the artefact that specialist owns,
4. evaluates the phase gate against the artefacts,
5. repeats from step 2 with the failure report attached when the gate fails,
6. writes an escalation and stops when the retry budget is exhausted.

The retry budget defaults to three attempts, matching the upstream doctrine.

### Gate criteria

A criterion is data, not prose. Six kinds are supported:

| Kind | Passes when |
|------|-------------|
| `artifact` | The artefact exists and was produced |
| `min-length` | The artefact is at least the given number of characters |
| `min-items` | The deliverables section holds at least the given number of items |
| `section` | The artefact carries the given heading |
| `contains` | The artefact contains the given string |
| `not-contains` | The artefact does not contain the given string |

Every criterion resolves to one of three outcomes:

- **pass** - the requirement is met,
- **fail** - the requirement is not met and somebody was supposed to meet it,
- **skip** - the artefact exists in the phase but no activated crew member
  produces it.

The skip case is the one that needs an explanation. A micro runbook with a
crew of seven has no designer, so the architecture gate cannot demand design
work. The rule is narrow on purpose. The artefact must be declared by the
phase, otherwise the corpus is invalid; and the producing specialist must be
absent from the activated crew, otherwise the criterion fails. A typo in a
criterion identifier is caught by the loader, not silently skipped.

<!-- mermaid:gate-evaluation.mmd -->

`mermaid
flowchart TD
  criterion["One gate criterion evaluated"] --> kind{"Criterion kind"}
  kind -->|artifact| a1["Artefact declared by the phase"]
  kind -->|min-length| l1["Artefact length against the minimum"]
  kind -->|min-items| i1["Deliverables section against the minimum"]
  kind -->|section| s1["Required heading present"]
  kind -->|contains| c1["Required string present"]
  kind -->|not-contains| n1["Forbidden string absent"]
  kind -->|count| t1["Artefacts produced against the minimum"]

  a1 --> producer{"Producer activated in this phase?"}
  producer -->|no| skip["Outcome: skip"]
  producer -->|yes| pass["Outcome: pass"]
  l1 --> pass
  i1 --> pass
  s1 --> pass
  c1 --> pass
  n1 --> pass
  t1 --> pass

  a1 -.-> fail["Outcome: fail"]
  l1 -.-> fail
  i1 -.-> fail
  s1 -.-> fail
  c1 -.-> fail
  n1 -.-> fail
  t1 -.-> fail
`

```mermaid
flowchart TD
  criterion["One gate criterion evaluated"] --> kind{"Criterion kind"}
  kind -->|artifact| a1["Artefact declared by the phase"]
  kind -->|min-length| l1["Artefact length against the minimum"]
  kind -->|min-items| i1["Deliverables section against the minimum"]
  kind -->|section| s1["Required heading present"]
  kind -->|contains| c1["Required string present"]
  kind -->|not-contains| n1["Forbidden string absent"]
  kind -->|count| t1["Artefacts produced against the minimum"]

  a1 --> producer{"Producer activated in this phase?"}
  producer -->|no| skip["Outcome: skip"]
  producer -->|yes| pass["Outcome: pass"]
  l1 --> pass
  i1 --> pass
  s1 --> pass
  c1 --> pass
  n1 --> pass
  t1 --> pass

  a1 -.-> fail["Outcome: fail"]
  l1 -.-> fail
  i1 -.-> fail
  s1 -.-> fail
  c1 -.-> fail
  n1 -.-> fail
  t1 -.-> fail
```

`

`

### Handoffs

`orchestrator/handoff.py` defines the transfer of work between two
specialists. The envelope carries the metadata, the context, the deliverable
request and the quality expectations, and it renders to markdown in the shape
of the upstream handoff template.

Every handoff is generated, never typed. That is the point: a specialist
cannot be handed a task without the context, the acceptance criteria and the
quality bar, because the runtime constructs the envelope.

<!-- mermaid:handoff-sequence.mmd -->

`mermaid
sequenceDiagram
  autonumber
  participant O as Agents Orchestrator
  participant T as Team builder
  participant P as Provider
  participant S as Specialist
  participant G as Quality gate
  participant D as Deliverables writer

  O->>T: resolve the crew for the phase
  T-->>O: activated members in roster order
  loop for each activated specialist
    O->>S: handoff envelope with context and acceptance criteria
    O->>P: artefact request with the upstream inputs
    P-->>O: artefact content
    O->>O: store the artefact and its metadata
  end
  O->>G: evaluate the phase gate against the artefacts
  G-->>O: verdict with every criterion outcome
  alt gate passes
    O->>D: phase recorded as passed
  else gate fails and attempts remain
    O->>P: repeat with the failure report attached
  else retry budget exhausted
    O->>D: escalation written into the package
  end
  O->>D: write the run package
`

```mermaid
sequenceDiagram
  autonumber
  participant O as Agents Orchestrator
  participant T as Team builder
  participant P as Provider
  participant S as Specialist
  participant G as Quality gate
  participant D as Deliverables writer

  O->>T: resolve the crew for the phase
  T-->>O: activated members in roster order
  loop for each activated specialist
    O->>S: handoff envelope with context and acceptance criteria
    O->>P: artefact request with the upstream inputs
    P-->>O: artefact content
    O->>O: store the artefact and its metadata
  end
  O->>G: evaluate the phase gate against the artefacts
  G-->>O: verdict with every criterion outcome
  alt gate passes
    O->>D: phase recorded as passed
  else gate fails and attempts remain
    O->>P: repeat with the failure report attached
  else retry budget exhausted
    O->>D: escalation written into the package
  end
  O->>D: write the run package
```

`

`

### Providers

`orchestrator/providers.py` defines the execution contract:

    class Provider(Protocol):
        name: str
        model: str
        def complete(self, request: AgentRequest) -> AgentResponse: ...

Two implementations ship with the runtime.

The **deterministic provider** composes the artefact from the definition, the
phase context and the upstream artefacts, using a fixed section layout:
Context, Objective, Approach, Deliverables, Acceptance Criteria, Risks and
Dependencies, Decision, Evidence and Status. It needs no network, so the
test suite and the demonstration run anywhere.

The **HTTP provider** posts the definition and the task to an OpenAI
compatible chat completion endpoint. The definition becomes the system
prompt, the phase context and the task become the user prompt.

Two behaviours of the deterministic provider are worth calling out because
the tests depend on them:

- **The verdict is derived, not hard coded.** A specialist whose definition
  claims sole authority over a verdict issues one. The verdict is positive
  unless a critical defect marker appears in the artefacts it was given.
- **The retry is not a repeat.** When the request carries failure feedback,
  the artefact gains a remediation section that answers each blocking
  criterion. A criterion on length can therefore pass on the second attempt.

<!-- mermaid:provider-abstraction.mmd -->

`mermaid
flowchart TB
  request["AgentRequest<br/>definition, task, phase context,<br/>upstream inputs, criteria, feedback"] --> protocol["Provider protocol<br/>complete returns an AgentResponse"]
  protocol --> deterministic["Deterministic provider"]
  protocol --> http["HTTP provider"]

  deterministic --> d1["No network needed"]
  deterministic --> d2["Fixed sections: context, objective,<br/>approach, deliverables, criteria,<br/>risks, decision, evidence, status"]
  deterministic --> d3["Remediation section on a retry"]

  http --> h1["OpenAI compatible chat completion"]
  http --> h2["The definition becomes the system prompt"]

  d1 --> response["AgentResponse<br/>content, provider, model"]
  d2 --> response
  d3 --> response
  h1 --> response
  h2 --> response
`

```mermaid
flowchart TB
  request["AgentRequest<br/>definition, task, phase context,<br/>upstream inputs, criteria, feedback"] --> protocol["Provider protocol<br/>complete returns an AgentResponse"]
  protocol --> deterministic["Deterministic provider"]
  protocol --> http["HTTP provider"]

  deterministic --> d1["No network needed"]
  deterministic --> d2["Fixed sections: context, objective,<br/>approach, deliverables, criteria,<br/>risks, decision, evidence, status"]
  deterministic --> d3["Remediation section on a retry"]

  http --> h1["OpenAI compatible chat completion"]
  http --> h2["The definition becomes the system prompt"]

  d1 --> response["AgentResponse<br/>content, provider, model"]
  d2 --> response
  d3 --> response
  h1 --> response
  h2 --> response
```

`

`

## The deliverables layer

`deliverables/pipeline.py` writes the package:

| File | Contents |
|------|----------|
| `project-brief.md` | The executive brief: status, decision, phase summary, artefacts, escalations and crew |
| `quality-gates.md` | Every gate, every criterion, every verdict |
| `trace.md` | The chronological execution trace and the handoff log |
| `run.json` | The complete run state, machine readable |
| `manifest.md` | The index of the package |
| `artifacts/` | One file per artefact, named after its identifier |
| `handoffs/` | One document per specialist boundary |

`deliverables/renderers.py` holds the three document renderers. The
brief is the one a stakeholder reads; the gate report is the one a reviewer
reads; the trace is the one an operator reads.

## The interface layer

### Command line

`cli.py` uses argparse with one subcommand per verb: `validate`,
`catalog`, `team`, `run`, `phases` and
`serve`. Every command can emit JSON.

### HTTP API and dashboard

`server/app.py` implements a small router over
`http.server.ThreadingHTTPServer`. The dashboard in
`server/static/` is plain HTML, CSS and JavaScript with no external
requests, so the whole interface works offline.

The server keeps the runs it produced in memory and writes each package to
the runs directory, so a run started from the browser is on disk in the same
place as a run started from the command line.

<!-- mermaid:dashboard-architecture.mmd -->

`mermaid
flowchart TB
  browser["Browser"] --> page["static/index.html"]
  page --> css["static/styles.css"]
  page --> appjs["static/app.js"]
  appjs --> store["Store abstraction"]
  store -->|live mode| api["/api/ endpoints on the local server"]
  store -->|static mode| baked["data/site.json"]
  appjs --> markdown["static/markdown.js"]
  markdown --> panels["Roster, scenarios, runs, inspector"]
  api --> panels
  baked --> panels
  panels --> chrome["Toasts, skeletons, keyboard shortcuts,<br/>responsive grid"]
  favicon["static/favicon.svg"] --> page
`

```mermaid
flowchart TB
  browser["Browser"] --> page["static/index.html"]
  page --> css["static/styles.css"]
  page --> appjs["static/app.js"]
  appjs --> store["Store abstraction"]
  store -->|live mode| api["/api/ endpoints on the local server"]
  store -->|static mode| baked["data/site.json"]
  appjs --> markdown["static/markdown.js"]
  markdown --> panels["Roster, scenarios, runs, inspector"]
  api --> panels
  baked --> panels
  panels --> chrome["Toasts, skeletons, keyboard shortcuts,<br/>responsive grid"]
  favicon["static/favicon.svg"] --> page
```

`

`

## Data flow of one run

<!-- mermaid:run-data-flow.mmd -->

`mermaid
flowchart TD
  slug["Runbook slug"] --> scenario["catalog.runbook: scenario and phases"]
  scenario --> built["team.build_team: crew with activation rules"]
  built --> phases{"For each phase"}
  phases -->|yes| playbook["catalog.playbooks: the phase playbook"]
  playbook --> members["team.members_for_phase: activated members"]
  members --> envelope["build_handoff: the transfer envelope"]
  envelope --> request["provider.complete: the artefact"]
  request --> stored["artifacts: content by artefact id"]
  stored --> gate["evaluate_gate: the verdict"]
  gate --> again{"Verdict fails and attempts remain?"}
  again -->|yes| feedback["Feedback: the failed criteria"]
  feedback --> request
  again -->|no| escalate["Escalation written"]
  phases -->|no| package["write_package"]
  package --> files["Brief, gate report, trace, run.json, artefacts, handoffs"]
`

```mermaid
flowchart TD
  slug["Runbook slug"] --> scenario["catalog.runbook: scenario and phases"]
  scenario --> built["team.build_team: crew with activation rules"]
  built --> phases{"For each phase"}
  phases -->|yes| playbook["catalog.playbooks: the phase playbook"]
  playbook --> members["team.members_for_phase: activated members"]
  members --> envelope["build_handoff: the transfer envelope"]
  envelope --> request["provider.complete: the artefact"]
  request --> stored["artifacts: content by artefact id"]
  stored --> gate["evaluate_gate: the verdict"]
  gate --> again{"Verdict fails and attempts remain?"}
  again -->|yes| feedback["Feedback: the failed criteria"]
  feedback --> request
  again -->|no| escalate["Escalation written"]
  phases -->|no| package["write_package"]
  package --> files["Brief, gate report, trace, run.json, artefacts, handoffs"]
```

`

`

## Diagrams

Every diagram in this document and in the README is kept as a raw Mermaid
file under [docs/diagrams](docs/diagrams). The script
[scripts/embed-diagrams.py](scripts/embed-diagrams.py) embeds those files
into the documents, and the continuous integration fails when a document and
its diagrams have drifted apart.

| File | Diagram |
|------|---------|
| [system-context.mmd](docs/diagrams/system-context.mmd) | The operator, the interfaces, the engine, the corpus and the package |
| [layered-architecture.mmd](docs/diagrams/layered-architecture.mmd) | The five layers and the direction of the dependencies |
| [runtime-pipeline.mmd](docs/diagrams/runtime-pipeline.mmd) | The corpus, the catalogue, the team builder, the engine and the deliverables |
| [pipeline-flow.mmd](docs/diagrams/pipeline-flow.mmd) | The phase loop, the gate, the retry budget and the escalation |
| [gate-evaluation.mmd](docs/diagrams/gate-evaluation.mmd) | The criterion kinds and the pass, fail and skip outcomes |
| [gate-failure-policy.mmd](docs/diagrams/gate-failure-policy.mmd) | The upstream rule for a failed gate |
| [handoff-sequence.mmd](docs/diagrams/handoff-sequence.mmd) | One phase from the orchestrator to the provider and the gate |
| [team-builder.mmd](docs/diagrams/team-builder.mmd) | The activation rules and the intersection that forms a crew |
| [run-data-flow.mmd](docs/diagrams/run-data-flow.mmd) | The data flow of one run |
| [run-package.mmd](docs/diagrams/run-package.mmd) | The files the package writer produces |
| [provider-abstraction.mmd](docs/diagrams/provider-abstraction.mmd) | The provider contract and its two implementations |
| [dashboard-architecture.mmd](docs/diagrams/dashboard-architecture.mmd) | The store abstraction, the panels and the markdown renderer |
| [deployment-topology.mmd](docs/diagrams/deployment-topology.mmd) | The pipelines and the deployment surfaces |
| [repository-layout.mmd](docs/diagrams/repository-layout.mmd) | The modules of the repository |

## Extension points

| To add | Do this |
|--------|---------|
| A specialist | Write `corpus/agents/<division>/<slug>.md` |
| A division | Create the directory and add the entry to `corpus/divisions.json` |
| A phase | Write `corpus/playbooks/phase-<n>-<slug>.json` with its gate |
| A scenario | Add a runbook to `corpus/runbooks.json` |
| A gate check | Add a criterion kind to `evaluate_criterion` |
| A model backend | Implement the provider protocol and register it in `build_provider` |
| An interface | Add a route in `server/app.py` or a command in `cli.py` |

## Deliberate non-goals

- **No multi-tenancy.** One process, one corpus, one catalogue.
- **No persistence layer.** Runs are written as files, not stored in a
  database.
- **No scheduling.** The runtime executes a pipeline when it is asked to.
- **No agent-to-agent network calls.** A specialist never calls another
  specialist. Every transfer goes through the handoff envelope, which is what
  keeps the run reproducible and auditable.
