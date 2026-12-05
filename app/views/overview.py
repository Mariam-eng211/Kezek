"""Overview: the front page. The drone hovering over a field (a looping video), one line, one button,
then the original front-page content: why Kezek, what we measured, how it works, where to go next."""
from __future__ import annotations

import streamlit as st

from app import common as K

# Served by Streamlit from app/static (server.enableStaticServing in .streamlit/config.toml).
VIDEO, POSTER = "app/static/hero.mp4", "app/static/hero.jpg"

HERO_CSS = f"""
<style>
  [data-testid="stMainBlockContainer"], .block-container {{padding: 0 !important; max-width: 100% !important;}}
  [data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] {{gap: 0;}}
  /* the top bar floats over the picture on this page only */
  header[data-testid="stHeader"] {{background: linear-gradient(180deg, rgba(10,22,18,.45), rgba(10,22,18,0));
                                  border-bottom: 0;}}
  header[data-testid="stHeader"] a, header[data-testid="stHeader"] span,
  header[data-testid="stHeader"] p, header[data-testid="stHeader"] button {{color: #fff !important;}}
  header[data-testid="stHeader"] svg {{fill: currentColor;}}
  .st-key-kz_hero {{
      position: relative; overflow: hidden; min-height: 100vh; padding: 0 4.5vw; gap: 0; color: #fff;
      background: #2a2420 url({POSTER}) 66% 50% / cover no-repeat;
  }}
  .st-key-kz_hero [data-testid="stElementContainer"]:has(.kz-hero-video) {{
      position: absolute; inset: 0; width: 100% !important; height: 100%; z-index: 0; margin: 0;
  }}
  .st-key-kz_hero [data-testid="stElementContainer"]:has(.kz-hero-video) * {{height: 100%; margin: 0;}}
  .kz-hero-video {{position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover;
                  object-position: 66% 50%; animation: kz-fade 1.2s ease-out both;}}
  @keyframes kz-fade {{from {{opacity: 0;}} to {{opacity: 1;}}}}
  @media (prefers-reduced-motion: reduce) {{.kz-hero-video {{display: none;}}}}
  .st-key-kz_hero::before {{
      content: ""; position: absolute; inset: 0; z-index: 1; pointer-events: none;
      background:
        radial-gradient(ellipse 70% 55% at 18% 34%, rgba(10,22,18,.32) 0%, rgba(10,22,18,0) 70%),
        linear-gradient(180deg, rgba(10,22,18,.30) 0%, rgba(10,22,18,0) 34%, rgba(10,22,18,0) 58%,
                        rgba(10,22,18,.64) 100%);
  }}
  h1.kz-hero-h {{font-size: clamp(3.2rem, 7.2vw, 7.4rem) !important; font-weight: 450 !important;
                letter-spacing: -0.05em; line-height: .98; color: #fff !important; max-width: 7.6em;
                margin: 0; padding: calc(11vh + 4rem) 0 0 0; position: relative; z-index: 2;}}
  .st-key-kz_hero_foot {{
      position: absolute; left: 4.5vw; right: 4.5vw; bottom: 7vh; width: auto !important; z-index: 2;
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
  .st-key-kz_go button:hover {{background: {K.C['accent']} !important; border-color: {K.C['accent']} !important;
                              color: #fff !important;}}
  .st-key-kz_body {{max-width: 1360px; margin: 0 auto; padding: 4.5rem 4.5vw 5rem 4.5vw; gap: 1rem;}}
  .kz-sec {{font-size: clamp(1.8rem, 3vw, 2.4rem); font-weight: 500; letter-spacing: -0.035em;
           margin: 3.6rem 0 1.2rem 0; color: {K.C['ink']};}}
  .kz-sec:first-child {{margin-top: 0;}}
  .kz-why {{font-size: clamp(1.25rem, 1.9vw, 1.6rem); line-height: 1.38; letter-spacing: -0.02em;
           color: {K.C['ink']}; max-width: 34em; margin: 0 0 .8rem 0;}}
  .kz-name {{color: {K.C['muted']}; font-size: .98rem; margin: 0;}}
  .kz-name b {{color: {K.C['accent']}; font-weight: 500;}}
</style>
"""


def render():
    K.style()
    st.logo(str(K.ROOT / "app" / "static" / "kezek-logo-white.svg"), size="large")
    st.markdown(HERO_CSS, unsafe_allow_html=True)

    with st.container(key="kz_hero"):
        st.markdown(f"<video class='kz-hero-video' src='{VIDEO}' poster='{POSTER}' autoplay muted loop "
                    f"playsinline preload='auto' aria-hidden='true'></video>", unsafe_allow_html=True)
        st.markdown("<h1 class='kz-hero-h'>Find it. Fix it. Prove it.</h1>", unsafe_allow_html=True)
        with st.container(key="kz_hero_foot"):
            st.markdown("<p class='kz-hero-p'>Kezek finds sick crops across hundreds of farms, tells each farmer "
                        "what to do for free, and proves the fix with a second drone flight. Paid by the "
                        "company that needs the harvest.</p>", unsafe_allow_html=True)
            if st.button("See it in action", key="kz_go"):
                st.session_state["kz_autoplay"] = True
                st.switch_page(st.session_state["_pages"]["Mission control"])

    with st.container(key="kz_body"):
        body()


def body():
    H = K.headline_numbers()
    e1, e2, e3 = H["e1"], H["e2"], H["e3"]

    st.markdown("<h2 class='kz-sec'>Why Kezek</h2>"
                "<p class='kz-why'>Sugar factories, cotton clusters, food processors and agroholdings depend on "
                "hundreds of supplier farms, but their few agronomists can visit only a few farms a day. Dry "
                "patches, weeds and nutrient problems are found late, and nobody checks whether the fix worked. "
                "Kezek ranks the day's farms (riskiest and closest first), sends drones with a small AI model "
                "to find the exact spot, alerts the farmer for free, and flies again a week later to prove the "
                "fix. The "
                "drones keep sharing the work even if the radio to the ground drops.</p>"
                "<p class='kz-name'><b>Kezek</b> (кезек) means 'turn' or 'queue' in Kyrgyz.</p>",
                unsafe_allow_html=True)

    st.markdown("<h2 class='kz-sec'>What we measured</h2>", unsafe_allow_html=True)
    soil = K.soil_test()
    cards = []
    if e1:
        cards.append(K.stat("Found sooner · E1", 100 * e1["kezek"], "%", vs=f"vs {e1['sweep']:.0%}",
                            body=f"Stressed plots found in the first 25% of the mission, Kezek vs a row-by-row "
                                 f"sweep. Median of {e1['n_fields']} held-out fields."))
    if e2:
        cards.append(K.stat("Better than a formula · E2", 100 * e2["prec_model"], "%", vs=f"vs {e2['prec_ndvi']:.0%}",
                            body=f"Of the AI's top-20% picks are truly stressed, vs the NDVI formula (AUC "
                                 f"{e2['auc_model']:.2f} vs {e2['auc_ndvi']:.2f}). {e2['n_images']:,} test images."))
    if e3 and e3.get("Link loss, hybrid") is not None:
        cards.append(K.stat("Keeps going · E3", 100 * e3["Link loss, hybrid"], "%",
                            vs=f"vs {e3['Link loss, central-only']:.0%}",
                            body="Of stressed plots still found when the ground link drops at 40%: drones that "
                                 "coordinate themselves vs drones that wait for orders."))
    if soil and {"v2", "v3"} <= set(soil["models"]):
        v2, v3 = soil["models"]["v2"], soil["models"]["v3"]
        cards.append(K.stat("Works on lighter soil · E4", 100 * v3["lighter"] / v3["normal"], "%", decimals=1,
                            vs=f"vs {100 * v2['lighter'] / v2['normal']:.0f}%",
                            body="Of the v3 AI's accuracy kept when the soil is made 1.3x brighter, like drier "
                                 "Central Asian fields; the old v2 model loses much more."))
    for i, (col, html) in enumerate(zip(st.columns(len(cards) or 1, gap="large"), cards)):
        with col:
            st.markdown(html.replace("animation-delay:0.00s", f"animation-delay:{0.12 * i:.2f}s"),
                        unsafe_allow_html=True)
    if (e1 and e1["fake"]) or (e2 and e2["fake"]):
        st.warning("Some results come from FAKE test scores. Do not use them in the deck.")

    st.markdown("<h2 class='kz-sec'>How it works</h2>", unsafe_allow_html=True)
    steps = [("01", "Prioritize", "Today's visit list from the buyer's farm list, last season's problem "
                                  "farms, farmer calls and a rough satellite look. Riskiest and closest first."),
             ("02", "Check", "The agronomist flies three drones there. A small AI model scores each plot and "
                             "every drone takes the best score ÷ (1 + distance), claimed so no two overlap."),
             ("03", "Fix", "The farmer gets a free alert in Russian or English: where, what, what to do. "
                           "Outbreaks go to a sprayer, grouped into trips."),
             ("04", "Prove", "About a week later a second flight checks the plot: proven fixed, treated "
                             "again, or sent to a sprayer after two tries.")]
    for col, (n, t, text) in zip(st.columns(4, gap="large"), steps):
        with col:
            st.markdown(f"<div class='kz-card'><div class='kz-step'>{n}</div><h4>{t}</h4><p>{text}</p></div>",
                        unsafe_allow_html=True)
    st.page_link(st.session_state["_pages"]["How it works"], label="Watch it as a 3D film")

    st.markdown("<h2 class='kz-sec'>Explore</h2>", unsafe_allow_html=True)
    pages = [("Mission control", "Watch the sweep and Kezek race on the same field, then cut the ground "
                                 "link or lose a drone."),
             ("Buyer dashboard", "A season across a buyer's farms: the daily visit list, problems found, "
                                 "fixes proven."),
             ("Farmer dashboard", "What the farmer gets: map, to-do list, printable report."),
             ("Evidence", "E1 to E4 on held-out fields, and satellite alone vs drone AI."),
             ("Digital twin", "The field, drones and radio links in 3D."),
             ("The drone", "What a Kezek drone carries, part by part, in 3D."),
             ("Tech stack", "How the parts fit: camera, AI, planner, radio, dashboards."),
             ("Business", "Who pays, unit economics, market size, why now and the $10,000 ask.")]
    for row in (pages[:4], pages[4:]):
        for col, (title, line) in zip(st.columns(4, gap="large"), row):
            with col:
                st.markdown(f"<div class='kz-card'><h4>{title}</h4><p>{line}</p></div>", unsafe_allow_html=True)
                st.page_link(st.session_state["_pages"][title], label=f"Open {title}")

    st.write("")
    st.markdown("<div class='kz-note'><b>What is real and what is simulated.</b> The photos, labels and AI "
                "scores are real (held-out Agriculture-Vision images of US farms). The drones are simulated "
                "on a laptop, with time measured as a share of a full sweep. Two ESP32 boards add a real "
                "radio heartbeat. Kezek's own drone is designed (3D model and parts list); we build the first "
                "ones after the hackathon. Nothing here has flown over a Kyrgyz field yet: that is the pilot.</div>",
                unsafe_allow_html=True)
