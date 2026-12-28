# Architecture

This document describes how the Agency Runtime is put together and why each
layer exists. For the analysis of the project the runtime is modelled on,
see [UPSTREAM-NOTES.md](UPSTREAM-NOTES.md).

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

### Handoffs

`orchestrator/handoff.py` defines the transfer of work between two
specialists. The envelope carries the metadata, the context, the deliverable
request and the quality expectations, and it renders to markdown in the shape
of the upstream handoff template.

Every handoff is generated, never typed. That is the point: a specialist
cannot be handed a task without the context, the acceptance criteria and the
quality bar, because the runtime constructs the envelope.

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

## Data flow of one run

    runbook slug
        -> catalog.runbook(slug)            the scenario and its phases
        -> team.build_team(...)             the crew, with activation rules
        -> for each phase:
             playbook = catalog.playbooks[phase]
             members = team.members_for_phase(phase, playbook)
             for each member:
                 handoff = build_handoff(...)
                 response = provider.complete(request)
                 artifacts[deliverable.id] = response.content
             verdict = evaluate_gate(gate, playbook, activated, artifacts)
             while verdict fails and attempts remain:
                 feedback = the failed criteria
                 repeat the phase with the feedback attached
             if verdict still fails:
                 write the escalation and stop
        -> write_package(state, output_dir)
        -> project-brief.md, quality-gates.md, trace.md, run.json, artefacts, handoffs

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
