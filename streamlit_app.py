"""Streamlit front end for the Agency Runtime.

This file is an optional deployment target for the project. The runtime
package itself has no third party dependencies; Streamlit is only needed to
run this front end, and the rest of the repository works without it.

The application is a thin shell over the same engine the command line
interface uses: it loads the corpus, assembles a crew from a runbook,
executes the phase pipeline with its quality gates and writes the run
package out for download.
"""

from __future__ import annotations

import inspect
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Tuple

REPO_ROOT = Path(__file__).resolve().parent
SRC_DIR = REPO_ROOT / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import streamlit as st

from agency_runtime.catalog.loader import load_catalog
from agency_runtime.config import Settings
from agency_runtime.deliverables.pipeline import write_package
from agency_runtime.orchestrator.engine import Orchestrator, RunState
from agency_runtime.team.builder import build_team

st.set_page_config(
    page_title="Agency Runtime",
    page_icon="A",
    layout="wide",
    initial_sidebar_state="expanded",
)

BADGES = (
    '<img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" height="22" alt="Python">'
    '<img src="https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white" height="22" alt="Streamlit">'
    '<img src="https://img.shields.io/badge/zero-dependencies-f59e0b" height="22" alt="Zero dependencies">'
    '<img src="https://img.shields.io/badge/pipeline-7%20phases-5b8cff" height="22" alt="Seven phases">'
)


@st.cache_resource(show_spinner=False)
def load_catalogue():
    """Load and cache the corpus for this session."""

    settings = Settings.from_env()
    return load_catalog(settings.corpus_dir)


def fill_width() -> dict:
    """Return the keyword that makes a widget fill its container.

    Streamlit renamed the option, so the helper keeps the application
    working on both the older and the newer releases.
    """

    try:
        parameters = inspect.signature(st.dataframe).parameters
    except (TypeError, ValueError):
        return {"use_container_width": True}
    if "width" in parameters:
        return {"width": "stretch"}
    return {"use_container_width": True}


def runs_directory() -> Path:
    """Return the directory that holds the packages produced in this session."""

    if "runs_dir" not in st.session_state:
        st.session_state["runs_dir"] = tempfile.mkdtemp(prefix="agency-runtime-")
    return Path(st.session_state["runs_dir"])


def execute_run(catalog, runbook_slug: str, project: str) -> Tuple[RunState, Path]:
    """Run the pipeline and write the package, returning the state and the directory."""

    state = Orchestrator(catalog).run(runbook_slug, project)
    package = write_package(state, runs_directory() / state.run_id)
    return state, package.directory


def zip_package(directory: Path) -> bytes:
    """Return the run package as a zip archive."""

    buffer = tempfile.SpooledTemporaryFile()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(directory.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(directory))
    buffer.seek(0)
    return buffer.read()


def render_roster(catalog) -> None:
    """Render the searchable roster of specialists."""

    left, right = st.columns([2, 3])
    with left:
        query = st.text_input("Search the roster", placeholder="backend, evidence, launch", key="roster_query")
    with right:
        division_labels = {division.label: division.key for division in catalog.division_list()}
        chosen = st.multiselect(
            "Divisions",
            options=list(division_labels),
            default=list(division_labels),
            key="roster_divisions",
        )

    agents = catalog.search(query) if query else catalog.agent_list()
    selected_divisions = {division_labels[label] for label in chosen}
    agents = [agent for agent in agents if agent.division in selected_divisions]

    if not agents:
        st.info("No specialist matches that search.")
        return

    st.caption(f"{len(agents)} specialist(s) match.")
    columns = st.columns(3)
    for index, agent in enumerate(agents):
        with columns[index % 3]:
            with st.container(border=True):
                st.markdown(f"**{agent.emoji}  {agent.name}**")
                st.caption(agent.division.replace("-", " ").title())
                st.write(agent.description)
                st.caption(agent.vibe)


def render_crew(catalog, runbook) -> None:
    """Render the crew, the activation rules and the phase plan of a runbook."""

    team = build_team(runbook, catalog.agents)

    left, right = st.columns([3, 2])
    with left:
        st.markdown(f"#### {runbook.title}")
        st.write(runbook.summary)
        st.caption(f"Mode {runbook.mode} - duration {runbook.duration} - {len(team.members)} specialist(s)")
    with right:
        st.metric("Phases in this runbook", len(runbook.phases))
        st.metric("Specialists on the crew", len(team.members))

    st.markdown("##### Crew and activation")
    rows = []
    for member in team.members:
        rows.append(
            {
                "Specialist": member.agent.name,
                "Division": member.agent.division.replace("-", " ").title(),
                "Team": member.group,
                "Activation": member.activation.describe(),
                "Vibe": member.agent.vibe,
            }
        )
    st.dataframe(rows, **fill_width(), hide_index=True)

    st.markdown("##### Phase plan")
    plan = []
    for phase_number in runbook.phases:
        playbook = catalog.playbooks[phase_number]
        active = team.members_for_phase(phase_number, playbook)
        plan.append(
            {
                "Phase": phase_number,
                "Name": playbook.name,
                "Gate": playbook.gate.name,
                "Active specialists": len(active),
                "Artefacts": len(playbook.deliverables),
                "Objective": playbook.objective,
            }
        )
    st.dataframe(plan, **fill_width(), hide_index=True)

    doc_path = catalog.root / "runbooks" / f"{runbook.slug}.md"
    if doc_path.is_file():
        with st.expander("Runbook document"):
            st.markdown(doc_path.read_text(encoding="utf-8"))


def render_gate_results(state: RunState) -> None:
    """Render the verdict of every quality gate of a run."""

    rows = []
    for phase in state.phases:
        for gate in phase.gates:
            passed = sum(1 for item in gate.criteria if item.status == "pass")
            failed = sum(1 for item in gate.criteria if item.status == "fail")
            skipped = sum(1 for item in gate.criteria if item.status == "skip")
            rows.append(
                {
                    "Phase": phase.phase,
                    "Gate": gate.name,
                    "Attempt": gate.attempt,
                    "Verdict": gate.status,
                    "Passed": passed,
                    "Failed": failed,
                    "Skipped": skipped,
                    "Keepers": ", ".join(gate.keepers),
                }
            )
    st.dataframe(rows, **fill_width(), hide_index=True)

    for phase in state.phases:
        for gate in phase.gates:
            if not gate.criteria:
                continue
            with st.expander(f"Phase {phase.phase} - {gate.name} - criteria"):
                for criterion in gate.criteria:
                    marker = {"pass": "PASS", "fail": "FAIL", "skip": "SKIP"}.get(criterion.status, criterion.status)
                    st.markdown(f"- **{marker}** {criterion.criterion_id} - {criterion.description} ({criterion.detail})")


def render_run(state: RunState, directory: Path) -> None:
    """Render the result of a pipeline run."""

    columns = st.columns(4)
    columns[0].metric("Status", state.status)
    columns[1].metric("Phases passed", sum(1 for phase in state.phases if phase.status == "passed"))
    columns[2].metric("Artefacts", len(state.artifacts))
    columns[3].metric("Handoffs", len(state.handoffs))

    if state.escalations:
        for escalation in state.escalations:
            st.error(
                f"Phase {escalation['phase']} escalated after {escalation['attempts']} attempts. "
                f"Blocking criteria: {', '.join(item['criterion'] for item in escalation['blocking'])}. "
                f"Owner options: {', '.join(escalation['options'])}."
            )

    tabs = st.tabs(["Phases", "Quality gates", "Artefacts", "Handoffs", "Package"])

    with tabs[0]:
        rows = []
        for phase in state.phases:
            rows.append(
                {
                    "Phase": phase.phase,
                    "Name": phase.name,
                    "Status": phase.status,
                    "Specialists": len(phase.members),
                    "Artefacts": len(phase.artifacts),
                    "Started": phase.started_at,
                    "Finished": phase.finished_at,
                    "Objective": phase.objective,
                }
            )
        st.dataframe(rows, **fill_width(), hide_index=True)

    with tabs[1]:
        render_gate_results(state)

    with tabs[2]:
        if not state.artifacts:
            st.info("This run produced no artefacts.")
        else:
            selected = st.selectbox("Artefact", sorted(state.artifacts), key="artefact_picker")
            meta = state.artifact_meta.get(selected, {})
            st.caption(
                f"{meta.get('agent_name', 'unknown')} - {meta.get('title', selected)} - "
                f"{meta.get('characters', 0)} characters - attempt {meta.get('attempt', 1)}"
            )
            st.markdown(state.artifacts[selected])

    with tabs[3]:
        if not state.handoffs:
            st.info("This run produced no handoffs.")
        for index, handoff in enumerate(state.handoffs, start=1):
            with st.expander(f"{index}. {handoff.from_agent} to {handoff.to_agent}"):
                st.markdown(handoff.to_markdown())

    with tabs[4]:
        st.write(f"Package written to {directory}")
        st.download_button(
            "Download the run package",
            data=zip_package(directory),
            file_name=f"{state.run_id}.zip",
            mime="application/zip",
        )
        files = sorted(path.relative_to(directory).as_posix() for path in directory.rglob("*") if path.is_file())
        st.dataframe(files, **fill_width(), hide_index=True)


def main() -> None:
    """Render the whole application."""

    catalog = load_catalogue()
    stats = catalog.stats()

    st.markdown(BADGES, unsafe_allow_html=True)
    st.title("Agency Runtime")
    st.caption("Turn a roster of AI specialists into a coordinated, gated delivery pipeline.")

    columns = st.columns(4)
    columns[0].metric("Specialists", stats["agents"])
    columns[1].metric("Divisions", stats["divisions"])
    columns[2].metric("Phase playbooks", stats["playbooks"])
    columns[3].metric("Runbooks", stats["runbooks"])

    runbook_slugs = [runbook.slug for runbook in catalog.runbooks]
    runbook = catalog.runbook(runbook_slugs[0])

    with st.sidebar:
        st.header("Pipeline")
        chosen_slug = st.selectbox(
            "Runbook",
            runbook_slugs,
            index=0,
            format_func=lambda slug: catalog.runbook(slug).title,
            key="runbook_picker",
        )
        runbook = catalog.runbook(chosen_slug)
        project = st.text_input("Project name", value="Kisumu Health Access Platform", key="project_name")
        st.caption(f"Phases: {', '.join(str(phase) for phase in runbook.phases)}")
        st.caption(f"Crew: {len(build_team(runbook, catalog.agents).members)} specialist(s)")
        start = st.button("Run the pipeline", type="primary", **fill_width())
        st.caption("The deterministic provider runs the pipeline offline, so the result is reproducible.")

    if start:
        with st.spinner("Running the pipeline..."):
            state, directory = execute_run(catalog, chosen_slug, project.strip() or "Untitled Project")
        st.session_state["run"] = (state, directory)

    tabs = st.tabs(["Roster", "Crew", "Pipeline", "About"])
    with tabs[0]:
        render_roster(catalog)
    with tabs[1]:
        render_crew(catalog, runbook)
    with tabs[2]:
        if "run" in st.session_state:
            state, directory = st.session_state["run"]
            render_run(state, directory)
        else:
            st.info("Run the pipeline from the sidebar to populate this tab.")
    with tabs[3]:
        st.markdown(
            "The Agency Runtime reads a corpus of agent definitions, assembles a crew from a runbook "
            "roster, drives the work through a seven phase pipeline with quality gates and handoffs, "
            "and writes out a reviewable package of deliverables."
        )
        st.markdown(
            "- The catalogue validates the roster before anything runs.\n"
            "- The team builder resolves activation rules into the crew that may act.\n"
            "- The phase engine holds the gates, retries a rejected phase and escalates when the "
            "retry budget is exhausted.\n"
            "- The deliverables writer produces the brief, the gate report, the trace, the artefacts "
            "and the handoff documents."
        )
        st.link_button("Source on GitHub", "https://github.com/OumaCavin/agency-runtime")
        st.link_button("Live dashboard", "https://oumacavin.github.io/agency-runtime/")


main()
