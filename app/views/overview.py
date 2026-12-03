"""Overview: the front page."""
from __future__ import annotations

import streamlit as st

from app import common as K


def render():
    K.style()
    H = K.headline_numbers()
    K.eyebrow("Kezek · кезек · 'turn' or 'queue' in Kyrgyz")
    st.markdown("# Which plot to check first")
    K.lede("A cooperative manages dozens of small plots. Walking all of them takes days, so dry patches, "
           "weeds and nutrient problems are found late. Kezek scores an aerial photo of every plot with a "
           "small AI model and sends drones to the most suspicious plots first, coordinating among themselves "
           "even if the ground link drops.")
    st.write("")

    a, b, c = st.columns(3, gap="medium")
    e1, e2, e3 = H["e1"], H["e2"], H["e3"]
    with a:
        if e1:
            st.markdown(f"<div class='kz-card'><div class='kz-step'>FOUND SOONER · E1</div>"
                        f"<div class='kz-big'>{e1['kezek']:.0%} <small>vs {e1['sweep']:.0%}</small></div>"
                        f"<p>stressed plots found in the first 25% of the mission, Kezek vs a row-by-row sweep. "
                        f"Median of {e1['n_fields']} held-out fields.</p></div>", unsafe_allow_html=True)
    with b:
        if e2:
            st.markdown(f"<div class='kz-card'><div class='kz-step'>BETTER THAN A FORMULA · E2</div>"
                        f"<div class='kz-big'>{e2['prec_model']:.0%} <small>vs {e2['prec_ndvi']:.0%}</small></div>"
                        f"<p>of the model's top-20% picks are truly stressed, vs the NDVI formula "
                        f"(AUC {e2['auc_model']:.2f} vs {e2['auc_ndvi']:.2f}). {e2['n_images']:,} test images.</p></div>",
                        unsafe_allow_html=True)
    with c:
        if e3 and e3.get("Link loss, hybrid") is not None:
            st.markdown(f"<div class='kz-card'><div class='kz-step'>KEEPS GOING · E3</div>"
                        f"<div class='kz-big'>{e3['Link loss, hybrid']:.0%} "
                        f"<small>vs {e3['Link loss, central-only']:.0%}</small></div>"
                        f"<p>of stressed plots still found when the ground link drops at 40%: drones that "
                        f"coordinate themselves vs drones that wait for orders.</p></div>", unsafe_allow_html=True)
    if (e1 and e1["fake"]) or (e2 and e2["fake"]):
        st.warning("Some results come from FAKE test scores. Do not use them in the deck.")

    st.write("")
    st.markdown("### How it works")
    steps = [("1 · Look", "One aerial photo per plot (red, green, blue and near-infrared)."),
             ("2 · Score", "A small AI model rates every plot 0-1: how likely it is stressed."),
             ("3 · Dispatch", "Each drone flies to the open plot with the best score ÷ (1 + distance), "
                              "and claims it so no two drones overlap."),
             ("4 · Verify and report", "Drones confirm up close. The cooperative gets a short to-do list "
                                       "in Russian or English.")]
    for col, (t, body) in zip(st.columns(4, gap="medium"), steps):
        with col:
            K.card(t, body)

    st.write("")
    st.markdown("### Explore")
    pages = [("views/mission.py", "Mission control", "Watch the sweep and Kezek race on the same field, "
              "then cut the ground link or lose a drone."),
             ("views/twin.py", "Digital twin", "The field, drones and radio links in 3D."),
             ("views/farm.py", "Farmer dashboard", "What the cooperative sees: map, to-do list, printable report."),
             ("views/evidence.py", "Evidence", "E1, E2 and E3 over 20 held-out fields.")]
    for col, (path, title, body) in zip(st.columns(4, gap="medium"), pages):
        with col:
            K.card(title, body)
            st.page_link(st.session_state["_pages"][title], label=f"Open {title}", icon=":material/arrow_forward:")

    st.write("")
    st.markdown("<div class='kz-note'><b>What is real and what is simulated.</b> The photos, labels and AI "
                "scores are real (held-out Agriculture-Vision images of US farms). The drones are simulated "
                "on a laptop, with time measured as a share of a full sweep. Two ESP32 boards add a real "
                "radio heartbeat. Nothing here has flown over a Kyrgyz field yet: that is the pilot.</div>",
                unsafe_allow_html=True)
