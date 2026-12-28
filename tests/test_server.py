"""Tests for the HTTP API and the dashboard."""

from __future__ import annotations

import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from typing import Iterator

import pytest

from agency_runtime.server.app import RunStore, make_handler


@pytest.fixture
def server(catalog, settings) -> Iterator[str]:
    """Run the API on a free port for the duration of a test."""

    store = RunStore()
    handler = make_handler(catalog, settings, store)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()


def get_json(base: str, path: str):
    """Fetch a JSON document from the API."""

    with urllib.request.urlopen(f"{base}{path}", timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def test_health_reports_the_service_is_up(server: str):
    """The health endpoint answers."""

    payload = get_json(server, "/api/health")

    assert payload["status"] == "ok"


def test_the_catalogue_is_served(server: str):
    """The catalogue summary is served."""

    payload = get_json(server, "/api/catalog")

    assert payload["agents"] == 18
    assert payload["divisions"] == 8


def test_the_divisions_are_served(server: str):
    """Every division is served with its label."""

    payload = get_json(server, "/api/divisions")
    labels = [division["label"] for division in payload["divisions"]]

    assert "Engineering" in labels
    assert len(payload["divisions"]) == 8


def test_the_agents_are_served_and_filtered(server: str):
    """The agent list can be filtered by division and by free text."""

    everything = get_json(server, "/api/agents")
    testing = get_json(server, "/api/agents?division=testing")
    searched = get_json(server, "/api/agents?q=idempotent")

    assert everything["count"] == 18
    assert testing["count"] == 3
    assert searched["count"] >= 1


def test_one_agent_is_served(server: str):
    """A single specialist is served by slug."""

    payload = get_json(server, "/api/agents/testing-reality-checker")

    assert payload["name"] == "Reality Checker"
    assert payload["division"] == "testing"


def test_an_unknown_agent_is_a_not_found(server: str):
    """An unknown slug returns a not found response."""

    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(f"{server}/api/agents/nobody", timeout=10)

    assert error.value.code == 404


def test_the_runbooks_are_served_with_their_crew(server: str):
    """A runbook is served with the crew it assembles."""

    payload = get_json(server, "/api/runbooks/startup-mvp")

    assert payload["mode"] == "NEXUS-Sprint"
    assert payload["team"]["size"] == 18
    assert len(payload["plan"]) == 7


def test_the_playbooks_are_served(server: str):
    """Every phase playbook is served."""

    payload = get_json(server, "/api/playbooks")

    assert len(payload["phases"]) == 7
    assert payload["phases"][0]["phase"] == 0


def test_a_run_can_be_started_and_read_back(server: str, settings):
    """A run is created through the API and can be fetched afterwards."""

    body = json.dumps({"runbook": "startup-mvp", "project": "API Project"}).encode("utf-8")
    request = urllib.request.Request(
        f"{server}/api/runs",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        created = json.loads(response.read().decode("utf-8"))

    assert created["status"] == "completed"
    assert created["project"] == "API Project"

    fetched = get_json(server, f"/api/runs/{created['run_id']}")
    assert fetched["run_id"] == created["run_id"]

    listed = get_json(server, "/api/runs")
    assert listed["runs"]


def test_a_run_can_be_read_artefact_by_artefact(server: str):
    """The artefacts of a run are served individually."""

    body = json.dumps({"runbook": "startup-mvp", "project": "API Project"}).encode("utf-8")
    request = urllib.request.Request(
        f"{server}/api/runs",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        created = json.loads(response.read().decode("utf-8"))

    payload = get_json(server, f"/api/runs/{created['run_id']}/artifacts/phase-1.task-list")

    assert "Senior Project Manager" in payload["content"]
    assert payload["meta"]["agent"] == "project-manager-senior"


def test_a_run_without_a_runbook_is_rejected(server: str):
    """A request without a runbook is refused."""

    request = urllib.request.Request(
        f"{server}/api/runs",
        data=json.dumps({"project": "No runbook"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request, timeout=10)

    assert error.value.code == 400


def test_the_dashboard_is_served(server: str):
    """The dashboard page is served from the same process."""

    with urllib.request.urlopen(f"{server}/", timeout=10) as response:
        body = response.read().decode("utf-8")

    assert "Agency Runtime" in body
    assert "/static/app.js" in body
