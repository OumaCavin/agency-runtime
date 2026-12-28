# Notes on the agency-agents project

This document is the analysis that the runtime in this repository is built on.
It records what the upstream project at
<https://github.com/OumaCavin/agency-agents> actually is, how its pieces fit
together, and where each idea is implemented here.

The upstream project is a fork of *The Agency*, an open source collection of
AI agent definitions created by Michael Sitarzewski and contributors, and it
is distributed under the MIT License.

## 1. What the upstream project is

At its core it is a **catalogue of agent definitions** with a **deployment
doctrine** attached.

An agent definition is a markdown file with a small frontmatter block and a
structured body:

```markdown
---
name: SRE (Site Reliability Engineer)
description: Expert site reliability engineer specializing in SLOs, error budgets, observability, chaos engineering, and toil reduction for production systems at scale.
color: "#e63946"
emoji: shield
vibe: Reliability is a feature. Error budgets fund velocity, spend them wisely.
---

# SRE (Site Reliability Engineer) Agent

## Identity and Memory
## Core Mission
## Critical Rules
## Playbook
## Deliverables
## Communication Style
```

Two properties matter and are easy to miss:

1. The **frontmatter is metadata for a catalogue**, not a prompt. The name,
   the description, the colour and the emoji exist so a tool can list and
   render the roster.
2. The **body is a contract**. The mission, the rules and the deliverables
   are written so that a specialist working from the definition alone knows
   what to produce and how it will be judged.

The catalogue is large: several hundred specialists, grouped into eighteen
divisions, from Engineering and Design through to Spatial Computing and
Specialized.

## 2. The anatomy of the repository

| Path | What it holds |
|------|---------------|
| `<division>/*.md` | The agent definitions themselves, one file per specialist |
| `divisions.json` | The division catalogue: label, icon and colour per division |
| `tools.json` | The catalogue of supported tools and their install contracts |
| `strategy/nexus-strategy.md` | The multi-agent orchestration doctrine |
| `strategy/playbooks/phase-*.md` | One playbook per phase of the pipeline |
| `strategy/runbooks/*.md` | Prose runbooks, one per delivery scenario |
| `strategy/runbooks.json` | The machine readable rosters for those runbooks |
| `strategy/coordination/` | The handoff templates and the activation prompts |
| `scripts/` | The conversion, installation and validation tooling |
| `integrations/` | The generated per-tool output of the conversion step |
| `examples/` | Worked examples of a workflow |
| `.github/workflows/` | The continuous integration checks |

Two files are the **source of truth** for the whole repository, and the
interesting engineering in the project is the discipline around them.

`divisions.json` declares every division with a display label, a
Lucide icon name and a brand colour. A check script fails the build when this
list disagrees with the directories on disk, with the directory arrays baked
into the conversion and lint scripts, or with the path filters in the lint
workflow. Adding a division therefore means touching the catalogue, the
scripts and the workflow together.

`tools.json` is the same idea for the supported command line tools.
Each entry carries the install contract: the identifier, the directories that
detect the tool, the destination templates, the render format, the install
mechanism, the scope and the version command. Two tools may share a render
format only if their rendered files are byte identical, which is what makes
the format field safe to key behaviour on. The file also carries the
presentation metadata the desktop application uses, and it deliberately
carries no application release state, because that is the consumer's concern
rather than the catalogue's.

The consequence of this design is worth stating plainly: **the repository
treats its own metadata as a contract and enforces it with checks rather than
with discipline.**

## 3. The orchestration doctrine

The `strategy/` directory is where the project stops being a
catalogue and becomes a system.

### The seven phases

The NEXUS doctrine defines a fixed pipeline:

| Phase | Name | Intent |
|-------|------|--------|
| 0 | Discover | Intelligence and Discovery |
| 1 | Strategize | Strategy and Architecture |
| 2 | Scaffold | Foundation and Scaffolding |
| 3 | Build | Build and Iterate |
| 4 | Harden | Quality and Hardening |
| 5 | Launch | Launch and Growth |
| 6 | Operate | Operate and Evolve |

The doctrine names the specialists active in each phase, the parallel
workstreams inside a phase, and the feedback loops at the boundaries.

### The activation modes

Three deployment configurations size the crew:

| Mode | Crew | Use case | Timeline |
|------|------|----------|----------|
| NEXUS-Full | Everyone | Enterprise product launch | 12-24 weeks |
| NEXUS-Sprint | 15-25 | Feature development, MVP build | 2-6 weeks |
| NEXUS-Micro | 5-10 | Bug fix, content campaign | 1-5 days |

### The quality gates

A gate sits between every pair of phases. The doctrine names the keeper of
each gate and what the gate demands:

| Boundary | Gate | Keeper | Pass criteria |
|----------|------|--------|---------------|
| 0 to 1 | Discovery Gate | Executive Summary Generator | Market validated, user need confirmed, regulatory path clear |
| 1 to 2 | Architecture Gate | Studio Producer and Reality Checker | Architecture complete, brand defined, budget approved, sprint plan realistic |
| 2 to 3 | Foundation Gate | DevOps Automator and Evidence Collector | Continuous delivery working, skeleton app running, monitoring active |
| 3 to 4 | Feature Gate | Agents Orchestrator | All tasks pass verification, no critical bugs, performance baselines met |
| 4 to 5 | Production Gate | Reality Checker, sole authority | User journeys complete, cross-device consistent, security validated |
| 5 to 6 | Launch Gate | Studio Producer and Analytics Reporter | Deployment successful, systems stable, growth channels active |

The failure handling is stated as explicitly as the success criteria:

<!-- mermaid:gate-failure-policy.mmd -->

`mermaid
flowchart TD
  fail["Gate fails"] --> report["Gate keeper writes a specific failure report"]
  report --> route["Orchestrator routes the failure to the responsible agents"]
  route --> loop["Failed items re-enter the development and verification loop"]
  loop --> budget{"Re-attempts below the maximum of three?"}
  budget -->|yes| loop
  budget -->|no| escalate["Escalation raised to the named owner"]
  escalate --> decision["The owner decides"]
  decision --> fix["Fix"]
  decision --> descope["Descope"]
  decision --> risk["Accept with risk"]
`

```mermaid
flowchart TD
  fail["Gate fails"] --> report["Gate keeper writes a specific failure report"]
  report --> route["Orchestrator routes the failure to the responsible agents"]
  route --> loop["Failed items re-enter the development and verification loop"]
  loop --> budget{"Re-attempts below the maximum of three?"}
  budget -->|yes| loop
  budget -->|no| escalate["Escalation raised to the named owner"]
  escalate --> decision["The owner decides"]
  decision --> fix["Fix"]
  decision --> descope["Descope"]
  decision --> risk["Accept with risk"]
```

`

`

Three ideas in that block drive the design of this runtime: **the failure
report is written**, **the retry budget is bounded**, and **the final
decision belongs to a named owner**.

### The handoff protocol

The coordination directory holds the templates for every transfer of work. The
standard handoff has four parts:

1. **Metadata** - from, to, phase, task reference, priority, timestamp.
2. **Context** - project, current state, relevant files, dependencies, constraints.
3. **Deliverable Request** - what is needed, acceptance criteria, references.
4. **Quality Expectations** - what must pass, what evidence is required, who receives it next.

There are also dedicated templates for the verification verdict, in both the
passing and the failing form, and for the escalation.

The stated reason for having them is worth repeating: **consistent handoffs
prevent context loss, which is the number one cause of multi-agent
coordination failure.**

### The runbooks

A runbook is a delivery scenario: a named situation, a mode, a duration and a
crew. The prose runbook in `strategy/runbooks/` describes the week
by week execution. Its machine readable twin, `strategy/runbooks.json`,
holds the roster, and it is structured in three deliberate ways:

- Agents are referenced by **slug**, defined as the stem of the agent file.
  A display name can drift, a slug cannot, which is what makes the roster
  rename proof and testable.
- Roster groups are split into **Core Team** (always active), **Growth Team**
  (activated in a later week) and **Support Team** (activated as needed).
- The `mode` field carries the NEXUS activation mode, so a one-click
  team deployment can size itself from the same record.

## 4. The tooling layer

The scripts directory implements the delivery path from a catalogue to a
working tool installation.

- The **conversion** step renders an agent definition into the file format a
  particular tool expects. The render formats include the identity format
  used by several tools, the TOML format, several markdown formats, the skill
  format, the editor rules format and others. The conversion step writes into
  `integrations/`, and a checksum manifest pins the generated output
  so an accidental change to a renderer is caught.
- The **installation** step copies the rendered agents into the directories a
  tool reads, with per-tool detection, per-agent or roster install kinds, and
  careful handling of files the user has already changed.
- The **validation** scripts check the divisions catalogue, the tools
  catalogue and the runbook rosters against the repository, and a dedicated
  script checks that every agent definition satisfies the lint rules.
- A large family of **shell test scripts** exercises the installer and the
  converter: selection completeness, path collisions, symlinked output,
  parallel failures, frontmatter edge cases, placeholder handling and more.

The continuous integration workflows mirror that structure: one workflow per
catalogue check, one for the lint, one for the installer.

## 5. What the upstream project does not have

The doctrine is complete and the delivery tooling is thorough, but **nothing
executes the pipeline**. The phases, the gates, the handoffs and the
escalation path are described in prose and in templates. There is no engine
that:

- loads a roster and resolves which specialists are activated in which phase,
- opens a handoff with the upstream context and the acceptance criteria,
- evaluates a gate against the artefacts a phase actually produced,
- retries a rejected phase with the failure report attached,
- stops at the retry budget and escalates to a named owner,
- and writes the resulting package of artefacts.

That gap is what this repository closes.

## 6. Concept mapping

| Upstream concept | Where it lives here |
|------------------|---------------------|
| Agent definition with frontmatter and body sections | `corpus/agents/<division>/<slug>.md`, parsed by `src/agency_runtime/catalog/frontmatter.py` and `models.py` |
| `divisions.json` as the source of truth | `corpus/divisions.json`, checked against the directories by `catalog/loader.py` |
| Phase playbooks with active specialists | `corpus/playbooks/phase-*.json`, loaded into `Playbook` objects |
| Runbook rosters with slug references and activation | `corpus/runbooks.json` and `team/builder.py` |
| Core, later-phase and as-needed teams | The `always`, `phase` and `on-demand` activation kinds in `team/builder.py` |
| The seven phase pipeline | The phase loop in `orchestrator/engine.py` |
| Quality gates with named keepers and criteria | The `gate` block of every playbook, evaluated by `evaluate_gate` |
| Maximum three re-attempts, then escalation | `Orchestrator.max_attempts` and the escalation record in `RunState.escalations` |
| Fix, descope, or accept with risk | The `options` list of the escalation record |
| Handoff templates | `orchestrator/handoff.py` and the rendered files under `handoffs/` |
| Verification verdict, pass and fail | The gate criteria of kinds `contains`, `not-contains` and `artifact` |
| The Agents Orchestrator as the pipeline controller | `ORCHESTRATOR_SLUG`, the sender of every handoff |
| The Reality Checker as the sole authority | The `is_verdict_owner` property and the verdict block of every artefact |
| The desktop application that browses the roster | The dashboard in `server/static/` and the JSON API in `server/app.py` |
| The conversion and installation scripts | The provider contract in `orchestrator/providers.py`, which renders a definition into a tool-ready artefact |

## 7. Design decisions taken here, and why

**Gates are evaluated against artefacts, not against assertions.** The
runtime does not ask a specialist whether the work is done. It inspects the
artefact and checks the criterion: does it exist, is it long enough, does it
carry the required section, does it contain the required string. This is the
upstream principle of evidence over claims, made mechanical.

**A criterion without a producer is skipped, not failed.** A micro runbook
with a crew of seven does not have a designer, and the design related
criteria of the architecture gate must not block it. The rule is narrow: the
artefact has to be declared by the phase, and the producing specialist has to
be absent from the activated crew. Otherwise it fails.

**The catalogue is validated before the run starts.** The loader refuses a
roster that names a missing specialist, a playbook that names a missing
specialist, a criterion on an undeclared artefact, a division directory that
the catalogue does not know and a runbook that selects a phase that does not
exist. This follows the upstream check scripts, moved to the front door
because a runtime that fails during a run is worse than one that refuses to
start.

**The retry report is fed back to the specialist.** The second attempt is not
the first attempt again. The failure criteria travel with the request, and
the artefact carries a remediation section that answers each point. The
deterministic provider does exactly this, which is why a length criterion can
pass on the second attempt.

**A verdict is derived from the upstream artefacts.** The reality checker
issues a positive verdict only when no critical defect marker appears in the
artefacts it was given. A critical defect therefore blocks the release, the
gate fails, the retry budget is spent and the run escalates. The happy path
is not hard coded, it is the result of the defect being absent.

**The default provider needs no network.** A deterministic provider composes
the artefact from the definition and the context. It makes the runtime
testable, makes the demo reproducible on any machine and keeps the continuous
integration free of secrets.

## 8. What this repository adds on top

- A runtime that executes the doctrine rather than describing it.
- A machine readable phase model where the gate criteria are data, not prose.
- A team builder with activation rules that decide when a group may act.
- A handoff protocol that is generated, not typed, so context cannot be lost
  by omission.
- A deliverable package: brief, gate report, trace, artefacts and handoffs.
- A command line interface and a browser dashboard over the same catalogue.
- A test suite that proves the gate, retry and escalation behaviour, including
  the failure paths.
