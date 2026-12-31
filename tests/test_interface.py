"""End to end tests for the dashboard interface.

These tests drive the running application with a headless browser, so they
check what a visitor actually sees instead of what the source contains. The
module is skipped when Playwright is not installed, because the browser is a
development dependency rather than a runtime dependency of the package.
"""

from __future__ import annotations

import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Iterator, List, Tuple

import pytest

from agency_runtime.server.app import RunStore, make_handler

REPO_ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = REPO_ROOT / "corpus"

pytest.importorskip("playwright.sync_api", reason="Playwright is not installed")

DESKTOP = {"width": 1440, "height": 900}


@pytest.fixture
def server(catalog, settings) -> Iterator[str]:
    """Run the dashboard on a free port for the duration of a test."""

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


@pytest.fixture
def browser_page(server: str) -> Iterator[Tuple[object, List[str]]]:
    """Open the dashboard in a headless browser and collect its problems."""

    from playwright.sync_api import sync_playwright

    problems: List[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--no-sandbox"])
        context = browser.new_context(viewport=DESKTOP)
        page = context.new_page()
        page.on(
            "console",
            lambda message: problems.append(f"console {message.type}: {message.text}")
            if message.type == "error"
            else None,
        )
        page.on("pageerror", lambda error: problems.append(f"page error: {error}"))
        page.goto(server, wait_until="networkidle")
        page.wait_for_selector("#agent-list .agent", timeout=15000)
        try:
            yield page, problems
        finally:
            context.close()
            browser.close()


def test_the_roster_announces_how_many_specialists_match(browser_page):
    """The roster reports the number of matching specialists."""

    page, _ = browser_page

    assert page.inner_text("#roster-status").strip() == "18 specialists available"


def test_an_empty_search_explains_itself(browser_page):
    """A search that matches nothing says so instead of showing an empty panel."""

    page, _ = browser_page

    page.fill("#agent-search", "zzz-no-such-specialist")
    page.wait_for_timeout(500)

    status = page.inner_text("#roster-status").strip()
    assert "No specialist matches" in status
    assert page.inner_text("#agent-list").strip() != ""


def test_the_filter_lives_in_the_address(browser_page):
    """The division filter and the search are part of the address."""

    page, _ = browser_page

    page.click("#division-chips .chip:nth-child(2)")
    page.wait_for_timeout(400)
    page.fill("#agent-search", "idempotent")
    page.wait_for_timeout(500)

    url = page.url
    assert url.endswith("#roster?division=design&q=idempotent")


def test_a_shared_view_is_restored(browser_page, server: str):
    """A shared address reopens the same filtered roster."""

    page, _ = browser_page

    page.goto(f"{server}/#roster?division=testing&q=evidence")
    page.reload()
    page.wait_for_selector("#agent-list .agent", timeout=15000)
    page.wait_for_timeout(600)

    assert page.input_value("#agent-search") == "evidence"
    assert page.inner_text("#roster-status").strip() == "2 specialists available"
    assert "testing" in page.inner_text("#agent-list")


def test_the_shortcut_list_opens_and_closes(browser_page):
    """The question mark opens the shortcut list and escape closes it."""

    page, _ = browser_page

    page.keyboard.press("?")
    page.wait_for_selector("#shortcuts-dialog[open]", timeout=5000)
    assert "Copy the open artefact" in page.inner_text("#shortcuts-dialog")

    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    assert page.get_attribute("#shortcuts-dialog", "open") is None


def test_the_gallery_link_is_hidden_in_the_live_application(browser_page):
    """The live application does not link to a gallery it does not serve."""

    page, _ = browser_page

    assert page.is_hidden("#gallery-link")


def test_the_alert_region_is_present_from_the_start(browser_page):
    """The alert region exists in the document before anything goes wrong."""

    page, _ = browser_page

    assert page.locator("#alert-region").count() == 1
    assert page.get_attribute("#alert-region", "role") == "alert"


def test_the_application_reports_no_console_error(browser_page):
    """The dashboard runs without a console error."""

    page, problems = browser_page

    page.click("#runbook-list .runbook")
    page.wait_for_selector("#team-view:not(.hidden)", timeout=10000)

    assert problems == []


def test_the_static_build_answers_a_search(tmp_path):
    """The published build filters the roster in the browser, like the API does."""

    import importlib.util
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    from agency_runtime.catalog.loader import load_catalog

    spec = importlib.util.spec_from_file_location(
        "build_demo_site", REPO_ROOT / "scripts" / "build-demo-site.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    catalog = load_catalog(CORPUS_DIR)
    payload = module.build_payload(catalog, "startup-mvp", "Static build test")
    site = tmp_path / "site"
    module.write_site(payload, site)

    handler = partial(SimpleHTTPRequestHandler, directory=str(site))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=["--no-sandbox"])
            page = browser.new_page(viewport=DESKTOP)
            try:
                page.goto(f"{base}/index.html", wait_until="networkidle")
                page.wait_for_selector("#agent-list .agent", timeout=15000)
                assert page.inner_text("#roster-status").strip() == "18 specialists available"

                page.fill("#agent-search", "evidence")
                page.wait_for_timeout(700)
                status = page.inner_text("#roster-status").strip()
                assert status.endswith("specialists available")
                assert 0 < int(status.split(" ")[0]) < 18

                page.fill("#agent-search", "zzz-no-such-specialist")
                page.wait_for_timeout(700)
                assert "No specialist matches" in page.inner_text("#roster-status")

                page.goto(f"{base}/gallery.html", wait_until="networkidle")
                page.wait_for_selector(".gallery-grid img", timeout=15000)
                assert page.locator(".gallery-grid img").count() >= 1
            finally:
                browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()
