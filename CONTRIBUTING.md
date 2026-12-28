# Contributing to Agency Runtime

Thank you for taking the time to contribute. This project is maintained by
Cavin Otieno (OumaCavin).

## Commit message format

Every commit follows the conventional commit format:

    <type>(<scope>): <description>

The type is one of:

| Type | Use it for |
|------|------------|
| `feat` | A new capability the runtime did not have before |
| `fix` | A bug fix |
| `docs` | Documentation only changes |
| `refactor` | A change that neither fixes a bug nor adds a feature |
| `perf` | A performance improvement |
| `test` | Adding or correcting tests |
| `build` | Build system, packaging or dependency changes |
| `ci` | Continuous integration changes |
| `chore` | Maintenance that fits nowhere else |
| `style` | Formatting only |

The scope names the area of the change, for example `catalog`, `team`,
`orchestrator`, `deliverables`, `server`, `cli` or `corpus`.

The description is written in the imperative mood and explains what changed,
not how the diff was produced. Keep it on one line.

Examples that are accepted:

    feat(orchestrator): add the escalation path for exhausted gate retries
    fix(cli): read the provider from the settings when the flag is absent

Examples that are rejected:

    update stuff
    WIP
    feat: everything

A scope is optional, but a description is never optional. The check is
enforced by `scripts/check-commit-messages.sh`, which the continuous
integration workflow runs on every push.

## Git identity

Author every commit with the identity configured for this repository:

    git config user.name "OumaCavin"
    git config user.email "cavin.otieno012@gmail.com"

## Language and attribution rules

- All code, comments, documentation and user facing text are in English.
- No file may contain a reference to a product or organisation that the
  project does not depend on, and no non-Latin script.
- Every agent definition carries an `author` field in its frontmatter and a
  copyright line in the file header of new source files.
- Never commit credentials. The `.gitignore` keeps the runtime output
  directory out of the history.

## Development workflow

1. Create a branch named after the change, for example
   `feat/phase-gate-retry-budget`.
2. Make the change, and add a test that fails without it.
3. Run the checks locally:

       make test
       make lint
       make validate

4. Open a pull request that explains what changed and why.

## Adding to the corpus

### An agent definition

Create `corpus/agents/<division>/<slug>.md`. The slug is the file stem and
is what the runbooks reference, so choose it once and keep it stable. The
frontmatter must carry `name`, `description`, `color`, `emoji` and
`vibe`; `author` and `division` are added automatically or checked
against the directory. The body must carry the mission, the critical rules,
the deliverables and the communication style, because the runtime reads them
to compose the artefacts.

### A phase playbook

Create `corpus/playbooks/phase-<n>-<slug>.json`. Every artefact the phase
declares needs a producer, and the producer has to be listed in `active` or
in `on_demand`. Every gate criterion has to point at an artefact the phase
declares; the loader refuses anything else.

### A runbook

Add an entry to `corpus/runbooks.json` with the phases it covers and the
teams that make up the crew. Each team carries an activation rule: `always`,
`phase` with a `from` number, or `on-demand`.

After any corpus change run `make validate`. The validator is the same
check the continuous integration workflow performs.
