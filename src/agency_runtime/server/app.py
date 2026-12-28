"""A small JSON API and static dashboard, built on the standard library.

The API exposes the catalogue, the runbooks, the assembled teams and the
runs themselves. The dashboard in the browser is served from the same
process, so the whole system runs with a single command and no external
dependencies.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import parse_qs, unquote, urlparse

from ..catalog.loader import Catalog
from ..config import Settings
from ..deliverables.pipeline import write_package
from ..errors import AgencyError
from ..orchestrator.engine import Orchestrator, RunState
from ..team.builder import build_team

STATIC_DIR = Path(__file__).resolve().parent / "static"

_CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".json": "application/json; charset=utf-8",
}


class RunStore:
    """Keep the runs that this process produced."""

    def __init__(self) -> None:
        """Create an empty store."""

        self._runs: Dict[str, RunState] = {}
        self._lock = threading.Lock()

    def add(self, state: RunState) -> RunState:
        """Store a run and return it."""

        with self._lock:
            self._runs[state.run_id] = state
        return state

    def get(self, run_id: str) -> Optional[RunState]:
        """Return one run by identifier."""

        with self._lock:
            return self._runs.get(run_id)

    def list(self) -> List[RunState]:
        """Return every run, newest first."""

        with self._lock:
            return sorted(self._runs.values(), key=lambda run: run.started_at, reverse=True)


def make_handler(catalog: Catalog, settings: Settings, store: RunStore):
    """Build the request handler for a catalogue."""

    class AgencyHandler(BaseHTTPRequestHandler):
        """Serve the API and the dashboard."""

        server_version = "AgencyRuntime/1.0"
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002 - stdlib signature
            """Keep the console quiet unless something is wrong."""

            return

        # -- helpers ---------------------------------------------------

        def _send_bytes(self, payload: bytes, content_type: str, status: int = 200) -> None:
            """Write a response body with the right headers."""

            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(payload)

        def _send_json(self, payload: object, status: int = 200) -> None:
            """Write a JSON response."""

            body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
            self._send_bytes(body, "application/json; charset=utf-8", status)

        def _send_error(self, message: str, status: int = 400) -> None:
            """Write an error response."""

            self._send_json({"error": message}, status)

        def _read_json(self) -> dict:
            """Read and parse the request body."""

            length = int(self.headers.get("Content-Length") or 0)
            if not length:
                return {}
            raw = self.rfile.read(length).decode("utf-8")
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError as error:
                raise AgencyError(f"request body is not valid JSON: {error}") from error
            if not isinstance(payload, dict):
                raise AgencyError("request body must be a JSON object")
            return payload

        def _send_static(self, name: str) -> None:
            """Write a static file from the dashboard bundle."""

            path = (STATIC_DIR / name).resolve()
            if not path.is_file() or STATIC_DIR.resolve() not in path.parents:
                self._send_error("not found", 404)
                return
            content_type = _CONTENT_TYPES.get(path.suffix, "application/octet-stream")
            self._send_bytes(path.read_bytes(), content_type)

        # -- routing ---------------------------------------------------

        def do_GET(self) -> None:  # noqa: N802 - stdlib signature
            """Handle a read request."""

            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            query = parse_qs(parsed.query)

            if path == "/":
                self._send_static("index.html")
                return
            if path.startswith("/static/"):
                self._send_static(unquote(path[len("/static/"):]))
                return
            if path == "/api/health":
                self._send_json({"status": "ok", "version": "1.0.0"})
                return
            if path == "/api/catalog":
                self._send_json(catalog.stats())
                return
            if path == "/api/divisions":
                self._send_json({"divisions": [division.to_dict() for division in catalog.division_list()]})
                return
            if path == "/api/agents":
                division = (query.get("division") or [None])[0]
                search = (query.get("q") or [None])[0]
                agents = catalog.search(search) if search else catalog.agent_list()
                if division:
                    agents = [agent for agent in agents if agent.division == division]
                self._send_json({"count": len(agents), "agents": [agent.to_dict() for agent in agents]})
                return
            if path.startswith("/api/agents/"):
                slug = unquote(path[len("/api/agents/"):])
                try:
                    agent = catalog.agent(slug)
                except AgencyError as error:
                    self._send_error(str(error), 404)
                    return
                self._send_json(agent.to_dict())
                return
            if path == "/api/playbooks":
                self._send_json(
                    {
                        "phases": [
                            catalog.playbooks[phase].to_dict() for phase in sorted(catalog.playbooks)
                        ]
                    }
                )
                return
            if path == "/api/runbooks":
                self._send_json({"runbooks": [runbook.to_dict() for runbook in catalog.runbooks]})
                return
            if path.startswith("/api/runbooks/"):
                slug = unquote(path[len("/api/runbooks/"):])
                try:
                    runbook = catalog.runbook(slug)
                except AgencyError as error:
                    self._send_error(str(error), 404)
                    return
                team = build_team(runbook, catalog.agents)
                payload = runbook.to_dict()
                payload["team"] = team.to_dict()
                payload["plan"] = [
                    {
                        "phase": phase,
                        "name": catalog.playbooks[phase].name,
                        "gate": catalog.playbooks[phase].gate.name,
                        "crew": [member.agent.name for member in team.members_for_phase(phase, catalog.playbooks[phase])],
                    }
                    for phase in runbook.phases
                    if phase in catalog.playbooks
                ]
                self._send_json(payload)
                return
            if path == "/api/runs":
                self._send_json({"runs": [run.to_dict() for run in store.list()]})
                return
            if path.startswith("/api/runs/"):
                remainder = path[len("/api/runs/"):]
                if "/" in remainder:
                    run_id, _, tail = remainder.partition("/")
                    state = store.get(unquote(run_id))
                    if state is None:
                        self._send_error("unknown run", 404)
                        return
                    if tail.startswith("artifacts/"):
                        artifact_id = unquote(tail[len("artifacts/"):])
                        content = state.artifacts.get(artifact_id)
                        if content is None:
                            self._send_error("unknown artefact", 404)
                            return
                        self._send_json(
                            {
                                "id": artifact_id,
                                "meta": state.artifact_meta.get(artifact_id, {}),
                                "content": content,
                            }
                        )
                        return
                    self._send_error("not found", 404)
                    return
                state = store.get(unquote(remainder))
                if state is None:
                    self._send_error("unknown run", 404)
                    return
                self._send_json(state.to_dict())
                return
            self._send_error("not found", 404)

        def do_POST(self) -> None:  # noqa: N802 - stdlib signature
            """Handle a write request."""

            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            if path != "/api/runs":
                self._send_error("not found", 404)
                return

            try:
                payload = self._read_json()
            except AgencyError as error:
                self._send_error(str(error), 400)
                return

            runbook_slug = str(payload.get("runbook", "")).strip()
            project = str(payload.get("project", "")).strip()
            if not runbook_slug:
                self._send_error("runbook is required", 400)
                return
            if not project:
                self._send_error("project is required", 400)
                return

            try:
                orchestrator = Orchestrator(catalog)
                state = orchestrator.run(runbook_slug, project)
            except AgencyError as error:
                self._send_error(str(error), 400)
                return

            store.add(state)
            write_package(state, settings.runs_dir / state.run_id)
            self._send_json(state.to_dict(), 201)

    return AgencyHandler


def resolve_binding(host: Optional[str], port: Optional[int]) -> tuple:
    """Resolve the interface and port to bind.

    Managed platforms hand the port over in the PORT environment variable
    and expect the service to listen on every interface, so the environment
    wins over the command line default when it is present.
    """

    env_host = os.environ.get("AGENCY_HOST") or os.environ.get("HOST")
    env_port = os.environ.get("AGENCY_PORT") or os.environ.get("PORT")
    resolved_host = host or env_host or "127.0.0.1"
    if port is not None:
        resolved_port = int(port)
    elif env_port:
        resolved_port = int(env_port)
    else:
        resolved_port = 8765
    return resolved_host, resolved_port


def serve(catalog: Catalog, host: Optional[str] = None, port: Optional[int] = None, settings: Optional[Settings] = None) -> None:
    """Start the API and the dashboard and serve until interrupted."""

    settings = settings or Settings.from_env()
    store = RunStore()
    handler = make_handler(catalog, settings, store)
    bound_host, bound_port = resolve_binding(host, port)
    httpd = ThreadingHTTPServer((bound_host, bound_port), handler)
    shown = "127.0.0.1" if bound_host in ("0.0.0.0", "::") else bound_host
    print(f"Agency Runtime is serving on http://{shown}:{bound_port}")
    print(f"  catalogue : {catalog.stats()['agents']} specialists, {catalog.stats()['divisions']} divisions")
    print("  stop with Ctrl+C")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping.")
    finally:
        httpd.server_close()
