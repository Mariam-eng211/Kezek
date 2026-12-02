"""Smoke test for the Streamlit app: it loads and every scenario runs without an exception.

Uses fake scores when outputs/scores.csv does not exist, so it runs on any laptop.
"""
from __future__ import annotations

from pathlib import Path

import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")
APP = str(Path(__file__).resolve().parent.parent / "app" / "app.py")


def make_app():
    at = st_testing.AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert not at.exception, at.exception
    return at


def test_app_loads():
    at = make_app()
    assert [t.label for t in at.tabs] == ["Mission", "Results", "Cooperative report", "Cost"]


@pytest.mark.parametrize("scenario", ["Normal", "Ground link lost", "Drone 2 lost"])
def test_each_scenario_runs_to_the_end(scenario):
    at = make_app()
    at.selectbox[0].set_value(scenario).run()
    speed = [s for s in at.slider if s.label.startswith("Animation delay")][0]
    speed.set_value(0.0).run()
    at.button[0].click().run()          # Run both (pauses at 25%)
    assert not at.exception, at.exception
    at.button[1].click().run()          # Continue to the end
    assert not at.exception, at.exception


def test_report_language_toggle():
    at = make_app()
    at.radio[0].set_value("Русский").run()
    assert not at.exception, at.exception
