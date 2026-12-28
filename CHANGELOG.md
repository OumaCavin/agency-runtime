# Changelog

All notable changes to this project are documented in this file. The format
follows Keep a Changelog and the project uses semantic versioning.

## [1.0.0] - 2026-12-28

### Added

- Catalogue layer that parses agent definitions, the division catalogue, the
  phase playbooks and the runbook rosters, and validates that they agree.
- Team builder that resolves a runbook roster into a crew and applies the
  activation rules for the always, phase and on-demand teams.
- Phase engine that runs the seven phase pipeline, evaluates the quality
  gate of every phase, retries a failed gate with the failure report and
  escalates when the retry budget is exhausted.
- Handoff protocol that carries the project state, the deliverable request,
  the acceptance criteria and the quality expectations between specialists.
- Deterministic execution provider that composes every artefact from the
  specialist definition, plus an HTTP provider for OpenAI compatible
  endpoints.
- Deliverable layer that writes a reviewable package containing the project
  brief, the quality gate report, the execution trace, every artefact, every
  handoff and the machine readable run state.
- Command line interface with the catalog, team, run, validate, phases and
  serve commands.
- JSON API and browser dashboard that browse the roster, assemble a crew and
  execute a pipeline.
- Corpus of eighteen specialists across eight divisions, seven phase
  playbooks and three runbooks.
- Test suite covering the catalogue, the team builder, the engine, the
  providers, the deliverables, the command line interface and the API.
