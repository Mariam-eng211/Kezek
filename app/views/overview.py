"""Overview: the front page. A full-bleed picture of the drone, one line, one button."""
from __future__ import annotations

import streamlit as st

from app import common as K


def hero_css(img: str) -> str:
    return f"""
<style>
  [data-testid="stMainBlockContainer"], .block-container {{padding: 0 !important; max-width: 100% !important;}}
  [data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] {{gap: 0;}}
  .st-key-kz_hero {{
      position: relative; min-height: 100vh; padding: 0 4.5vw; gap: 0; color: #fff;
      background:
        radial-gradient(ellipse 70% 55% at 18% 30%, rgba(12,14,15,.30) 0%, rgba(12,14,15,0) 70%),
        linear-gradient(180deg, rgba(12,14,15,.40) 0%, rgba(12,14,15,0) 34%, rgba(12,14,15,0) 58%,
                        rgba(12,14,15,.62) 100%),
        url({img}) 66% 50% / cover no-repeat;
  }}
  .kz-hero-mark {{font-weight: 600; font-size: 1.1rem; letter-spacing: -0.02em; color: #fff;
                 padding-top: 3.1rem; margin: 0;}}
  h1.kz-hero-h {{font-size: clamp(3.2rem, 7.2vw, 7.4rem) !important; font-weight: 450 !important;
                letter-spacing: -0.05em; line-height: .98; color: #fff !important; max-width: 7.6em;
                margin: 0; padding: 11vh 0 0 0;}}
  .st-key-kz_hero_foot {{
      position: absolute; left: 4.5vw; right: 4.5vw; bottom: 7vh; width: auto !important;
      display: flex !important; flex-direction: row !important; flex-wrap: wrap;
      justify-content: space-between; align-items: flex-end; gap: 1.5rem 3rem;
  }}
  .st-key-kz_hero_foot > div {{width: auto !important; flex: 0 1 auto;}}
  .kz-hero-p {{color: #fff; font-size: clamp(1.05rem, 1.35vw, 1.35rem); line-height: 1.38; max-width: 31em;
              margin: 0;}}
  .st-key-kz_go button, .st-key-kz_go [data-testid="stBaseButton-secondary"] {{
      background: transparent !important; color: #fff !important; border: 1.5px solid #fff !important;
      padding: 1.05rem 2.6rem !important; min-height: 0;
  }}
  .st-key-kz_go button p {{font-size: 1.05rem !important; letter-spacing: .03em;}}
  .st-key-kz_go button:hover {{background: #fff !important; color: #111 !important;}}
  .st-key-kz_body {{max-width: 1360px; margin: 0 auto; padding: 4.5rem 4.5vw 5rem 4.5vw; gap: 1rem;}}
  .kz-sec {{font-size: clamp(1.8rem, 3vw, 2.4rem); font-weight: 500; letter-spacing: -0.035em;
           margin: 3.6rem 0 1.2rem 0; color: {K.C['ink']};}}
</style>
"""


def render():
    K.style()
    st.markdown(hero_css(K.asset_data_uri("hero.jpg", "image/jpeg")), unsafe_allow_html=True)

    with st.container(key="kz_hero"):
        st.markdown("<p class='kz-hero-mark'>Kezek</p>"
                    "<h1 class='kz-hero-h'>Which plot to check first.</h1>", unsafe_allow_html=True)
        with st.container(key="kz_hero_foot"):
            st.markdown("<p class='kz-hero-p'>Kezek ranks every plot from one aerial photo and sends drones "
                        "to the most suspicious ones first. They keep sharing the work when the radio to "
                        "the ground drops.</p>", unsafe_allow_html=True)
            if st.button("See it in action", key="kz_go"):
                st.session_state["kz_autoplay"] = True
                st.switch_page(st.session_state["_pages"]["Mission control"])

    with st.container(key="kz_body"):
        body()


def body():
    H = K.headline_numbers()
    e1, e2, e3 = H["e1"], H["e2"], H["e3"]
    st.markdown("<h2 class='kz-sec'>What we measured</h2>", unsafe_allow_html=True)
    a, b, c = st.columns(3, gap="large")
    with a:
        if e1:
            st.markdown(f"<div class='kz-card'><div class='kz-step'>Found sooner</div>"
                        f"<div class='kz-big'>{e1['kezek']:.0%} <small>vs {e1['sweep']:.0%}</small></div>"
                        f"<p>Stressed plots found in the first quarter of a mission, Kezek vs a row-by-row "
                        f"sweep. Median of {e1['n_fields']} held-out fields.</p></div>", unsafe_allow_html=True)
    with b:
        if e2:
            st.markdown(f"<div class='kz-card'><div class='kz-step'>Better than a formula</div>"
                        f"<div class='kz-big'>{e2['prec_model']:.0%} <small>vs {e2['prec_ndvi']:.0%}</small></div>"
                        f"<p>Of the model's top-20% picks are truly stressed, vs the NDVI formula "
                        f"(AUC {e2['auc_model']:.2f} vs {e2['auc_ndvi']:.2f}).</p></div>", unsafe_allow_html=True)
    with c:
        if e3 and e3.get("Link loss, hybrid") is not None:
            st.markdown(f"<div class='kz-card'><div class='kz-step'>Keeps going</div>"
                        f"<div class='kz-big'>{e3['Link loss, hybrid']:.0%} "
                        f"<small>vs {e3['Link loss, central-only']:.0%}</small></div>"
                        f"<p>Still found when the ground link drops at 40%: drones that share the work vs "
                        f"drones that wait for orders.</p></div>", unsafe_allow_html=True)
    if (e1 and e1["fake"]) or (e2 and e2["fake"]):
        st.warning("Some results come from FAKE test scores. Do not use them in the deck.")

    st.markdown("<h2 class='kz-sec'>How it works</h2>", unsafe_allow_html=True)
    steps = [("01", "Look", "One aerial photo per plot: red, green, blue and near-infrared."),
             ("02", "Score", "A small AI model rates every plot from 0 to 1."),
             ("03", "Dispatch", "Each drone takes the open plot with the best score ÷ (1 + distance) and "
                                "claims it, so no two drones overlap."),
             ("04", "Report", "Drones confirm up close. The cooperative gets a short to-do list.")]
    for col, (n, t, text) in zip(st.columns(4, gap="large"), steps):
        with col:
            st.markdown(f"<div class='kz-card'><div class='kz-step'>{n}</div><h4>{t}</h4><p>{text}</p></div>",
                        unsafe_allow_html=True)

    st.markdown("<h2 class='kz-sec'>Explore</h2>", unsafe_allow_html=True)
    pages = [("Mission control", "The sweep and Kezek race on the same field."),
             ("Digital twin", "The field, drones and radio links in 3D."),
             ("The drone", "What a Kezek drone carries, in 3D."),
             ("Farmer dashboard", "What the cooperative sees after a flight.")]
    for col, (title, line) in zip(st.columns(4, gap="large"), pages):
        with col:
            st.markdown(f"<div class='kz-card'><p>{line}</p></div>", unsafe_allow_html=True)
            st.page_link(st.session_state["_pages"][title], label=f"{title} →")

    st.write("")
    st.markdown("<div class='kz-note'><b>Real and simulated.</b> The photos, labels and AI scores are real "
                "(held-out Agriculture-Vision images of US farms). The drones are simulated, with time measured "
                "as a share of a full sweep. Two ESP32 boards add a real radio heartbeat. Nothing has flown "
                "over a Kyrgyz field yet: that is the pilot.</div>", unsafe_allow_html=True)
