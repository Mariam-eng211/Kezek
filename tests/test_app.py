"""Smoke tests for the Streamlit app: every page loads and the demo flows run without an exception.

Uses fake scores when outputs/scores.csv does not exist, so it runs on any laptop.
"""
from __future__ import annotations

import time
from pathlib import Path

import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")
pytest.importorskip("plotly")
ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app" / "app.py")
VIEWS = ["how", "mission", "twin", "drone", "farm", "buyer", "evidence", "model", "tech", "hardware", "business",
         "limits"]


def page(view: str, **state):
    """Run one page on its own with the shared styles, like app.py does."""
    script = f"""
import sys
sys.path.insert(0, {str(ROOT)!r})
from app import common as K
from app.views import {view} as V
K.style(); V.render()
"""
    at = st_testing.AppTest.from_string(script, default_timeout=180)
    for k, v in state.items():
        at.session_state[k] = v
    at.run()
    assert not at.exception, at.exception
    return at


def test_app_entry_loads_overview():
    at = st_testing.AppTest.from_file(APP, default_timeout=180)
    at.run()
    assert not at.exception, at.exception
    assert any("Find it. Fix it. Prove it." in m.value for m in at.markdown)


@pytest.mark.parametrize("view", VIEWS)
def test_every_page_loads(view):
    page(view)


@pytest.mark.parametrize("scenario", ["Normal", "Ground link lost", "Drone 2 lost", "Fix and prove (v3)"])
def test_mission_runs_to_the_end(scenario):
    at = page("mission")
    at.selectbox(key="m_scen").set_value(scenario).run()
    [s for s in at.slider if s.label.startswith("Animation delay")][0].set_value(0.0).run()
    at.button[0].click().run()          # Run both (pauses at 25%)
    assert not at.exception, at.exception
    at.button[1].click().run()          # Continue to the end
    assert not at.exception, at.exception


def test_mission_with_virtual_hardware_drone_loss():
    """Unplugging the (virtual) drone board during a run makes Drone 2 lost at that frame."""
    from kezek.hardware import VirtualLink

    link = VirtualLink(timeout_s=0.05, drone_ids=(2,))
    link.poll()                         # board seen alive
    at = page("mission", hw_link=link)
    at.selectbox(key="m_scen").set_value("Drone 2 lost").run()
    [s for s in at.slider if s.label.startswith("Animation delay")][0].set_value(0.0).run()
    link.unplug(2)
    time.sleep(0.1)                     # longer than the heartbeat timeout
    at.button[0].click().run()
    assert not at.exception, at.exception
    run = at.session_state["run"]
    assert run["hw_tick"] is not None
    assert any(e["kind"] == "drone_silent" for e in run["pair"]["right"]["result"].event_log)


def test_mission_fix_and_prove_blinks_the_virtual_board():
    """v3: each fix proven by simulated Drone 2 sends a 'proven' command to the drone board."""
    from kezek.hardware import VirtualLink

    link = VirtualLink(timeout_s=5, drone_ids=(2,))
    link.poll()
    at = page("mission", hw_link=link)
    at.selectbox(key="m_scen").set_value("Fix and prove (v3)").run()
    [s for s in at.slider if s.label.startswith("Animation delay")][0].set_value(0.0).run()
    at.button[0].click().run()
    at.button[1].click().run()
    assert not at.exception, at.exception
    res = at.session_state["run"]["pair"]["right"]["result"]
    assert res.proof and res.proof_complete
    if any(e["kind"] == "fix_proven" and e["drone"] == 2 for e in res.event_log):
        assert any(m.get("op") == "proven" for m in link.sent)
    assert any("fixes" in s.value for s in at.success)


def test_farm_dashboard_languages_and_downloads():
    for lang in ("Русский", "English"):
        at = page("farm", lang=lang)
        assert len(at.get("download_button")) == 2


def test_hardware_virtual_mode():
    at = page("hardware")
    at.radio(key="hw_mode").set_value("Virtual boards (no hardware)").run()
    assert not at.exception, at.exception
    assert at.session_state["hw_link"].name == "virtual"
