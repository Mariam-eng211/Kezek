"""Kezek app.   Run from the repo folder:   streamlit run app/app.py

Pages live in app/views/. Shared helpers (data, colours, drawing, hardware) in app/common.py.
Simulation: kezek/ (T1). Model and scores: kezek/ + scripts/make_scores.py (T2).
Texts: app/templates.yaml (Biz). Every assumption: config.yaml.

Rule from the plan: every number on screen comes from a file or from the simulator.
Nothing is typed in by hand. The app never trains anything and works with Wi-Fi off.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Streamlit puts this file's folder (app/) first on sys.path, so "import app" would find this
# file instead of the app/ package. Put the repo folder first and drop app/ from the path.
sys.path[:] = [str(ROOT)] + [p for p in sys.path
                             if p and Path(p).resolve() not in (ROOT, ROOT / "app")]
if "app" in sys.modules and not hasattr(sys.modules["app"], "__path__"):
    del sys.modules["app"]

import streamlit as st  # noqa: E402

from app import common as K  # noqa: E402
from app.views import business, evidence, farm, hardware, limits, mission, model, overview, twin  # noqa: E402

st.set_page_config(page_title="Kezek · which plot to check first", page_icon=":material/agriculture:",
                   layout="wide", initial_sidebar_state="expanded")

PAGES = {
    "Overview": st.Page(overview.render, title="Overview", icon=":material/home:", url_path="overview", default=True),
    "Mission control": st.Page(mission.render, title="Mission control", icon=":material/flight:", url_path="mission"),
    "Digital twin": st.Page(twin.render, title="Digital twin (3D)", icon=":material/view_in_ar:", url_path="twin"),
    "Farmer dashboard": st.Page(farm.render, title="Farmer dashboard", icon=":material/grass:", url_path="farm"),
    "Evidence": st.Page(evidence.render, title="Evidence (E1-E3)", icon=":material/insights:", url_path="evidence"),
    "AI model": st.Page(model.render, title="The AI model", icon=":material/neurology:", url_path="model"),
    "Hardware": st.Page(hardware.render, title="Hardware link", icon=":material/settings_input_antenna:",
                        url_path="hardware"),
    "Business": st.Page(business.render, title="Business case", icon=":material/payments:", url_path="business"),
    "Limits": st.Page(limits.render, title="Limits and sources", icon=":material/fact_check:", url_path="limits"),
}
st.session_state["_pages"] = PAGES

nav = st.navigation({
    "Product": [PAGES["Overview"], PAGES["Mission control"], PAGES["Digital twin"], PAGES["Farmer dashboard"]],
    "Proof": [PAGES["Evidence"], PAGES["AI model"]],
    "Build and business": [PAGES["Hardware"], PAGES["Business"], PAGES["Limits"]],
})
K.style()
K.sidebar()
nav.run()
