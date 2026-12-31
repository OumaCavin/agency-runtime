# Changelog

All notable changes to this project are documented in this file. The format
follows Keep a Changelog and the project uses semantic versioning.

## [Unreleased]

### Added

- Container image that runs the engine, its API and the dashboard, with a
  health check, and a workflow that publishes it to the GitHub Container
  Registry only after the image answered a request.
- Screenshot gallery published by the static build, so the recorded evidence
  of the working application travels with the deployment it documents.
- Mermaid diagrams for the continuous delivery pipeline, the container image,
  the deployment surfaces and the screenshot capture.
- Browser driven interface tests that check the roster count, the empty
  state, the shareable view, the shortcut list and the console output.

### Changed

- Dashboard states: a status region announces how many specialists match, an
  alert region reports a failed run, the inspector explains an empty search
  and offers a retry when the catalogue does not answer, and the elapsed time
  of a run is shown while the pipeline works.
- Dashboard navigation: the division filter and the search live in the
  address, the current view can be copied as a link, and the keyboard
  shortcuts are listed in the application.
- Accent colours moved from violet to cyan and teal, and every text and
  interface pair now clears the WCAG 2.2 contrast floor.
- The Mermaid sources are embedded in the documentation as fenced blocks
  again, so GitHub renders them in place.
- The Streamlit address is marked as waiting for the owner to publish the app
  publicly, because a private app answers with a sign in page.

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
