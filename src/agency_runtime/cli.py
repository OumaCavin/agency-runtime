"""Command line interface for the agency runtime."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .catalog.loader import Catalog, load_catalog
from .config import Settings
from .deliverables.pipeline import write_package
from .errors import AgencyError
from .orchestrator.engine import Orchestrator
from .orchestrator.providers import build_provider
from .team.builder import build_team

BANNER = "Agency Runtime"


def _catalogue(settings: Settings) -> Catalog:
    """Load the catalogue configured for this run."""

    return load_catalog(settings.corpus_dir)


def _emit(payload: object, as_json: bool, lines: List[str]) -> None:
    """Print either a JSON document or a set of formatted lines."""

    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        for line in lines:
            print(line)


def cmd_catalog_list(args: argparse.Namespace, settings: Settings) -> int:
    """List the specialists of the roster."""

    catalog = _catalogue(settings)
    if args.division:
        if args.division not in catalog.divisions:
            print(f"Unknown division: {args.division}", file=sys.stderr)
            return 2
        agents = list(catalog.division(args.division).agents)
    else:
        agents = catalog.agent_list()

    if args.search:
        matches = catalog.search(args.search)
        allowed = {agent.slug for agent in agents}
        agents = [agent for agent in matches if agent.slug in allowed]

    lines = [f"{BANNER} - {len(agents)} specialist(s)"]
    for agent in agents:
        lines.append("")
        lines.append(f"{agent.emoji} {agent.name}  [{agent.slug}]")
        lines.append(f"   Division : {agent.division}")
        lines.append(f"   Focus    : {agent.description}")
        lines.append(f"   Vibe     : {agent.vibe}")

    _emit(
        {
            "count": len(agents),
            "agents": [agent.to_dict() for agent in agents],
        },
        args.json,
        lines,
    )
    return 0


def cmd_catalog_show(args: argparse.Namespace, settings: Settings) -> int:
    """Show one specialist definition."""

    catalog = _catalogue(settings)
    try:
        agent = catalog.agent(args.slug)
    except AgencyError as error:
        print(str(error), file=sys.stderr)
        return 2

    lines = [
        f"{agent.emoji} {agent.name}",
        "",
        f"Slug       : {agent.slug}",
        f"Division   : {agent.division}",
        f"Colour     : {agent.color}",
        f"Vibe       : {agent.vibe}",
        f"Author     : {agent.author}",
        f"Definition : {agent.path}",
        "",
        agent.description,
        "",
        "Core mission:",
    ]
    lines.extend(f"- {item}" for item in agent.mission)
    lines.append("")
    lines.append("Critical rules:")
    lines.extend(f"{index}. {rule}" for index, rule in enumerate(agent.rules, start=1))
    lines.append("")
    lines.append("Deliverables:")
    lines.extend(f"- {item}" for item in agent.deliverables)

    _emit(agent.to_dict(), args.json, lines)
    return 0


def cmd_team_build(args: argparse.Namespace, settings: Settings) -> int:
    """Show the crew that a runbook assembles."""

    catalog = _catalogue(settings)
    try:
        runbook = catalog.runbook(args.runbook)
    except AgencyError as error:
        print(str(error), file=sys.stderr)
        return 2

    team = build_team(runbook, catalog.agents)
    lines = [
        f"{BANNER} - team for {runbook.title}",
        "",
        f"Runbook : {runbook.slug} ({runbook.mode}, {runbook.duration})",
        f"Summary : {runbook.summary}",
        f"Phases  : {', '.join(str(phase) for phase in runbook.phases)}",
        f"Crew    : {len(team.members)} specialist(s)",
        "",
    ]
    current_group = ""
    for member in team.members:
        if member.group != current_group:
            current_group = member.group
            lines.append(f"{current_group} ({member.activation.describe()})")
        lines.append(f"  - {member.agent.emoji} {member.agent.name} [{member.agent.slug}]")
    lines.append("")
    lines.append("Phase plan:")
    for phase_number in runbook.phases:
        playbook = catalog.playbooks.get(phase_number)
        if playbook is None:
            continue
        active = team.members_for_phase(phase_number, playbook)
        lines.append(f"  Phase {phase_number}: {playbook.name}")
        lines.append(f"    Gate  : {playbook.gate.name} ({len(playbook.gate.criteria)} criteria)")
        lines.append(f"    Crew  : {', '.join(member.agent.name for member in active) or 'none'}")

    _emit(team.to_dict(), args.json, lines)
    return 0


def cmd_run(args: argparse.Namespace, settings: Settings) -> int:
    """Run a delivery pipeline for a runbook."""

    catalog = _catalogue(settings)
    try:
        runbook = catalog.runbook(args.runbook)
    except AgencyError as error:
        print(str(error), file=sys.stderr)
        return 2

    try:
        provider = build_provider(args.provider or settings.provider, args.model)
    except AgencyError as error:
        print(str(error), file=sys.stderr)
        return 2

    orchestrator = Orchestrator(catalog, provider=provider, max_attempts=args.max_attempts)
    state = orchestrator.run(runbook.slug, args.project)

    output_root = Path(args.out) if args.out else settings.runs_dir / state.run_id
    package = write_package(state, output_root)

    lines = [
        f"{BANNER} - run {state.status}",
        "",
        f"Project  : {state.project}",
        f"Runbook  : {state.runbook} ({state.mode})",
        f"Crew     : {len(state.team)} specialist(s)",
        f"Phases   : {len(state.phases)} run, {sum(1 for p in state.phases if p.status == 'passed')} passed",
        f"Artefacts: {len(state.artifacts)}",
        f"Package  : {package.directory}",
        "",
    ]
    for phase in state.phases:
        gate = phase.gates[-1].status if phase.gates else "not evaluated"
        lines.append(f"  Phase {phase.phase} {phase.name}: {phase.status} (gate {gate})")
    if state.escalations:
        lines.append("")
        lines.append("Escalations:")
        for escalation in state.escalations:
            lines.append(f"  - phase {escalation['phase']} gate {escalation['gate']}: {len(escalation['blocking'])} blocking criteria")

    _emit(
        {
            "run": state.to_dict(),
            "package": package.to_dict(),
        },
        args.json,
        lines,
    )
    return 0 if state.status == "completed" else 1


def cmd_validate(args: argparse.Namespace, settings: Settings) -> int:
    """Validate the corpus and report what it contains."""

    try:
        catalog = _catalogue(settings)
    except AgencyError as error:
        print(f"Corpus is invalid: {error}", file=sys.stderr)
        return 1

    stats = catalog.stats()
    lines = [
        f"{BANNER} - corpus is valid",
        "",
        f"Root      : {stats['root']}",
        f"Divisions : {stats['divisions']}",
        f"Specialists: {stats['agents']}",
        f"Playbooks : {stats['playbooks']}",
        f"Runbooks  : {stats['runbooks']}",
        "",
    ]
    for division in catalog.division_list():
        lines.append(f"  {division.label:<20} {len(division.agents):>3} specialist(s)")
    lines.append("")
    for runbook in catalog.runbooks:
        lines.append(f"  {runbook.slug:<20} {runbook.mode:<14} {len(runbook.roster)} team(s)")

    _emit(
        {
            "valid": True,
            "stats": stats,
            "divisions": [division.to_dict() for division in catalog.division_list()],
            "runbooks": [runbook.to_dict() for runbook in catalog.runbooks],
        },
        args.json,
        lines,
    )
    return 0


def cmd_phases(args: argparse.Namespace, settings: Settings) -> int:
    """List the phase playbooks and their gates."""

    catalog = _catalogue(settings)
    lines = [f"{BANNER} - {len(catalog.playbooks)} phase(s)"]
    for phase_number in sorted(catalog.playbooks):
        playbook = catalog.playbooks[phase_number]
        lines.append("")
        lines.append(f"Phase {playbook.phase}: {playbook.name}")
        lines.append(f"  Objective : {playbook.objective}")
        lines.append(f"  Gate      : {playbook.gate.name} (keepers: {', '.join(playbook.gate.keepers)})")
        lines.append(f"  Specialists: {', '.join(playbook.active) or 'none'}")
        if playbook.on_demand:
            lines.append(f"  On demand : {', '.join(playbook.on_demand)}")
        lines.append("  Deliverables:")
        for deliverable in playbook.deliverables:
            lines.append(f"    - {deliverable.id} ({deliverable.agent})")
        lines.append("  Criteria:")
        for criterion in playbook.gate.criteria:
            lines.append(f"    - {criterion.id} [{criterion.kind}] {criterion.description}")

    _emit(
        {
            "phases": [catalog.playbooks[phase].to_dict() for phase in sorted(catalog.playbooks)],
        },
        args.json,
        lines,
    )
    return 0


def cmd_serve(args: argparse.Namespace, settings: Settings) -> int:
    """Start the HTTP API and dashboard."""

    from .server.app import serve

    catalog = _catalogue(settings)
    serve(catalog, host=args.host, port=args.port, settings=settings)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the command line interface."""

    parser = argparse.ArgumentParser(
        prog="agency",
        description="Agency Runtime - execute a roster of AI specialists as a delivery pipeline.",
    )
    parser.add_argument("--version", action="version", version=f"{BANNER} {__version__}")
    parser.add_argument(
        "--corpus",
        type=Path,
        default=None,
        help="Path to the corpus directory (defaults to the bundled corpus).",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of formatted text.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    catalog_parser = subparsers.add_parser("catalog", help="Browse the roster of specialists.")
    catalog_sub = catalog_parser.add_subparsers(dest="subcommand", required=True)

    list_parser = catalog_sub.add_parser("list", help="List the specialists.")
    list_parser.add_argument("--division", default=None, help="Only list one division.")
    list_parser.add_argument("--search", default=None, help="Filter the roster by free text.")
    list_parser.set_defaults(func=cmd_catalog_list)

    show_parser = catalog_sub.add_parser("show", help="Show one specialist definition.")
    show_parser.add_argument("slug", help="The slug of the specialist.")
    show_parser.set_defaults(func=cmd_catalog_show)

    team_parser = subparsers.add_parser("team", help="Assemble a crew from a runbook.")
    team_sub = team_parser.add_subparsers(dest="subcommand", required=True)
    build_parser_team = team_sub.add_parser("build", help="Show the crew of a runbook.")
    build_parser_team.add_argument("runbook", help="The slug of the runbook.")
    build_parser_team.set_defaults(func=cmd_team_build)

    run_parser = subparsers.add_parser("run", help="Run a delivery pipeline.")
    run_parser.add_argument("runbook", help="The slug of the runbook to execute.")
    run_parser.add_argument("--project", required=True, help="The name of the project being delivered.")
    run_parser.add_argument("--out", default=None, help="Directory to write the package into.")
    run_parser.add_argument("--provider", default=None, help="deterministic or http.")
    run_parser.add_argument("--model", default="", help="Model name for the http provider.")
    run_parser.add_argument("--max-attempts", type=int, default=3, help="Retry budget per quality gate.")
    run_parser.set_defaults(func=cmd_run)

    validate_parser = subparsers.add_parser("validate", help="Validate the corpus.")
    validate_parser.set_defaults(func=cmd_validate)

    phases_parser = subparsers.add_parser("phases", help="List the phase playbooks.")
    phases_parser.set_defaults(func=cmd_phases)

    serve_parser = subparsers.add_parser("serve", help="Start the API and the dashboard.")
    serve_parser.add_argument("--host", default=None, help="Interface to bind (defaults to AGENCY_HOST, then 127.0.0.1).")
    serve_parser.add_argument("--port", type=int, default=None, help="Port to bind (defaults to AGENCY_PORT, then PORT, then 8765).")
    serve_parser.set_defaults(func=cmd_serve)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Run the command line interface."""

    parser = build_parser()
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    if args.corpus:
        settings = Settings(
            corpus_dir=Path(args.corpus).expanduser().resolve(),
            runs_dir=settings.runs_dir,
            provider=settings.provider,
            model=settings.model,
        )

    try:
        return int(args.func(args, settings))
    except AgencyError as error:
        print(f"{BANNER}: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130
