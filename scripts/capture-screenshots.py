#!/usr/bin/env python3
"""Capture the screenshots that document the application.

The script starts the dashboard in process, drives it with a headless
browser and writes the images into docs/screenshots. Console errors and
failed requests are collected while it runs, and the script fails if the
application produced any, so a broken build cannot be published with
screenshots that still look fine.
"""

from __future__ import annotations

import argparse
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from agency_runtime.catalog.loader import load_catalog  # noqa: E402
from agency_runtime.config import Settings  # noqa: E402
from agency_runtime.server.app import RunStore, make_handler  # noqa: E402

DESKTOP = {"width": 1440, "height": 900}
MOBILE = {"width": 390, "height": 844}
SCALE = 2


def start_server(catalog, settings) -> Tuple[ThreadingHTTPServer, int]:
    """Start the dashboard on a free port and return the server and the port."""

    store = RunStore()
    handler = make_handler(catalog, settings, store)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, httpd.server_address[1]


def capture(page, name: str, output: Path, full: bool = False) -> str:
    """Save one screenshot and return the path it was written to."""

    target = output / name
    page.screenshot(path=str(target), full_page=full)
    return str(target.relative_to(REPO_ROOT))


def main() -> int:
    """Drive the application and capture the screenshots."""

    parser = argparse.ArgumentParser(description="Capture the dashboard screenshots.")
    parser.add_argument("--out", default=str(REPO_ROOT / "docs" / "screenshots"))
    parser.add_argument("--static", default=str(REPO_ROOT / "site"), help="Path of the static demo site.")
    args = parser.parse_args()

    output = Path(args.out)
    output.mkdir(parents=True, exist_ok=True)

    catalog = load_catalog(REPO_ROOT / "corpus")
    settings = Settings(corpus_dir=REPO_ROOT / "corpus", runs_dir=output / ".runs")
    httpd, port = start_server(catalog, settings)
    base = f"http://127.0.0.1:{port}"

    problems: List[str] = []
    written: List[str] = []

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=["--no-sandbox"])
            context = browser.new_context(viewport=DESKTOP, device_scale_factor=SCALE)
            page = context.new_page()

            page.on("console", lambda message: problems.append(f"console {message.type}: {message.text}") if message.type == "error" else None)
            page.on("pageerror", lambda error: problems.append(f"page error: {error} | {getattr(error, 'stack', '')}"))
            page.on("requestfailed", lambda request: problems.append(f"request failed: {request.url}"))

            page.goto(base, wait_until="networkidle")
            page.wait_for_selector("#agent-list .agent", timeout=15000)
            written.append(capture(page, "01-dashboard.png", output))

            # Filter the roster by division and search.
            page.click("#division-chips .chip:nth-child(2)")
            page.wait_for_timeout(350)
            page.fill("#agent-search", "idempotent")
            page.wait_for_timeout(500)
            written.append(capture(page, "02-roster-filter.png", output))
            page.fill("#agent-search", "")
            page.wait_for_timeout(400)

            # Select a scenario and inspect the crew.
            page.click("#runbook-list .runbook")
            page.wait_for_selector("#team-view:not(.hidden)", timeout=10000)
            page.wait_for_timeout(300)
            written.append(capture(page, "03-scenario-crew.png", output))

            page.click('.tab[data-tab="plan"]')
            page.wait_for_timeout(300)
            written.append(capture(page, "04-phase-plan.png", output))
            page.click('.tab[data-tab="crew"]')

            # Run the pipeline and capture the timeline.
            page.fill("#project-name", "Kisumu Health Access Platform")
            page.click("#run-button")
            page.wait_for_selector("#run-view:not(.hidden)", timeout=120000)
            page.wait_for_timeout(600)
            written.append(capture(page, "05-pipeline-run.png", output))
            written.append(capture(page, "06-pipeline-run-full.png", output, full=True))

            # Open an artefact and read the rendered document.
            page.click("#artifact-list .artifact-row")
            page.wait_for_selector("#viewer .prose", timeout=10000)
            page.wait_for_timeout(400)
            written.append(capture(page, "07-artefact-viewer.png", output))

            # The mobile layout.
            mobile_context = browser.new_context(viewport=MOBILE, device_scale_factor=SCALE)
            mobile_page = mobile_context.new_page()
            mobile_page.goto(base, wait_until="networkidle")
            mobile_page.wait_for_selector("#agent-list .agent", timeout=15000)
            mobile_page.wait_for_timeout(400)
            written.append(capture(mobile_page, "08-mobile.png", output))
            mobile_context.close()

            # The JSON API in the browser.
            api_page = context.new_page()
            api_page.goto(f"{base}/api/catalog", wait_until="networkidle")
            api_page.wait_for_timeout(300)
            written.append(capture(api_page, "09-api.png", output))
            api_page.close()

            context.close()

            # The static demo site, when it has been built.
            static_index = Path(args.static) / "index.html"
            if static_index.exists():
                static_page = browser.new_context(viewport=DESKTOP, device_scale_factor=SCALE).new_page()
                static_page.goto(static_index.resolve().as_uri(), wait_until="networkidle")
                static_page.wait_for_timeout(700)
                written.append(capture(static_page, "10-static-demo.png", output))

            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    print(f"Captured {len(written)} screenshot(s) into {output}")
    for name in written:
        print(f"  - {name}")

    if problems:
        print()
        print("The application reported problems while the screenshots were taken:", file=sys.stderr)
        for problem in dict.fromkeys(problems):
            print(f"  - {problem}", file=sys.stderr)
        return 1

    print()
    print("No console errors, page errors or failed requests were observed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
