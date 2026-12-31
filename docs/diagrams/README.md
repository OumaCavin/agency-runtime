# Architecture and system design diagrams

Every file in this directory holds raw Mermaid source: no markdown wrappers,
no code fences and no headings, so GitHub renders each file as a diagram.

The same files are embedded into the documentation by
[scripts/embed-diagrams.py](../../scripts/embed-diagrams.py), and the
continuous integration fails when a document and its diagrams have drifted
apart. Edit a diagram here and run the script, never the copy in the
markdown.

| File | Diagram |
|------|---------|
| [system-context.mmd](system-context.mmd) | The operator, the three interfaces, the engine, the corpus and the package |
| [layered-architecture.mmd](layered-architecture.mmd) | The five layers and the direction of the dependencies |
| [runtime-pipeline.mmd](runtime-pipeline.mmd) | The corpus, the catalogue, the team builder, the engine and the deliverables |
| [pipeline-flow.mmd](pipeline-flow.mmd) | The phase loop, the gate, the retry budget and the escalation |
| [gate-evaluation.mmd](gate-evaluation.mmd) | The seven criterion kinds and the pass, fail and skip outcomes |
| [gate-failure-policy.mmd](gate-failure-policy.mmd) | The upstream rule for a failed gate, retried three times |
| [handoff-sequence.mmd](handoff-sequence.mmd) | One phase from the orchestrator to the provider and the gate |
| [team-builder.mmd](team-builder.mmd) | The three activation rules and the intersection that forms a crew |
| [run-data-flow.mmd](run-data-flow.mmd) | The data flow of one run, from the runbook to the package |
| [run-package.mmd](run-package.mmd) | Every file the package writer produces |
| [provider-abstraction.mmd](provider-abstraction.mmd) | The provider contract and its two implementations |
| [dashboard-architecture.mmd](dashboard-architecture.mmd) | The store abstraction, the panels and the markdown renderer |
| [deployment-topology.mmd](deployment-topology.mmd) | The pipelines and the four deployment surfaces |
| [deployment-surfaces.mmd](deployment-surfaces.mmd) | Which surface runs what, and which one never sleeps |
| [ci-cd-pipeline.mmd](ci-cd-pipeline.mmd) | The checks, the Pages build and the container image |
| [container-image-layers.mmd](container-image-layers.mmd) | The layers of the image and what the container starts |
| [screenshot-capture-flow.mmd](screenshot-capture-flow.mmd) | How the images are taken, guarded and published |
| [repository-layout.mmd](repository-layout.mmd) | The modules of the repository and what each one holds |
