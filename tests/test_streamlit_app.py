"""Smoke test for the optional Streamlit deployment target.

Streamlit is not a runtime dependency of the package, so the test skips when
the front end is not installed. The end to end pipeline behaviour is covered
by the rest of the suite.
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
APP = REPO_ROOT / "streamlit_app.py"


def test_streamlit_app_renders_without_error() -> None:
    """The application renders the catalogue without raising."""

    app = AppTest.from_file(str(APP), default_timeout=180)
    app.run()

    assert not app.exception
    assert [button.label for button in app.button]
    assert [tab.label for tab in app.tabs]


def test_streamlit_app_runs_the_pipeline() -> None:
    """Pressing the run button executes the pipeline and shows the result."""

    app = AppTest.from_file(str(APP), default_timeout=300)
    app.run()

    assert not app.exception
    buttons = [button for button in app.button if button.label == "Run the pipeline"]
    assert buttons, "the run button is missing"

    buttons[0].click().run()

    assert not app.exception
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics.get("Status") == "completed"
    assert metrics.get("Phases passed") == "7"
