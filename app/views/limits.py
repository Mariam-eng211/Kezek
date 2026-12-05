"""Limits and sources: what we have not proved, how we talk about it, where facts come from."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app import common as K
from kezek.config import config_tags


def render():
    K.style()
    K.header("Limits and sources", "What we have not proved yet, and where every fact comes from.",
             "Saying what we have not proved, before anyone asks, is what makes the rest believable.")

    st.markdown("### Real vs simulated")
    st.dataframe(pd.DataFrame([
        {"Part": "Aerial photos and labels", "Status": "Real", "Detail": "Agriculture-Vision (CVPR 2020), US farms, aircraft imagery. Not satellite."},
        {"Part": "AI scores", "Status": "Real", "Detail": "Trained and tested on different fields; test scored once."},
        {"Part": "Kezek drone", "Status": "Designed, not built", "Detail": "3D design and parts list ($610-880, our estimate). First drones after the hackathon."},
        {"Part": "Drones flying", "Status": "Simulated", "Detail": "Grid simulator; time = share of a full sweep, not minutes."},
        {"Part": "Drone-to-drone radio", "Status": "Simulated", "Detail": "Assumed perfect: no range limits or lost messages."},
        {"Part": "Heartbeat and link loss", "Status": "Simulated + real ESP32 stand-in", "Detail": "Two ESP32 boards send a real ESP-NOW heartbeat."},
        {"Part": "Kyrgyz crops", "Status": "Not tested", "Detail": "Local validation is the pilot."},
        {"Part": "Savings (water, money, yield)", "Status": "Not measured", "Detail": "Finding stress sooner is how savings would happen."},
        {"Part": "Flight permits", "Status": "Not applied", "Detail": "Real flights need civil aviation registration and approval."},
    ]), hide_index=True, width="stretch")

    st.markdown("### How we talk about it")
    st.dataframe(pd.DataFrame([
        ("Our drones autonomously inspect fields", "Simulated drones in a laptop simulation"),
        ("We built our drone", "We designed our drone; this demo is its digital twin"),
        ("We use satellite imagery", "Aerial imagery captured by aircraft; satellite is a roadmap item"),
        ("Our AI detects crop disease", "It flags likely drying, weeds or nutrient problems for a person to verify"),
        ("Our model is 95% accurate", "AUC 0.84 and 96% precision in the top 20% (v3 model), on held-out US fields"),
        ("Satellite-proven", "A simulated 10 m satellite screen was no better than random on our test fields; "
                             "the satellite is one input to the visit list, never proof"),
        ("It predicts yield", "It ranks which plots to check first; it does not forecast harvests"),
        ("It works on Kyrgyz fields today", "Tested on held-out US fields; the soil test (E4) is a good sign; "
                                            "the pilot will collect and test on local photos"),
        ("A decentralized drone swarm", "Three simulated drones that share work when the ground link drops"),
        ("It never fails", "In simulation, after the link dropped at 40%, hybrid still found 94% vs 54%"),
        ("It saves water / money", "We have not measured savings; the pilot will"),
        ("No one else does this", "We found no local service that offers this; we cannot rule one out"),
        ("It runs on drones in real time", "Scoring takes [measured] ms per plot on a laptop CPU"),
    ], columns=["Never say", "Say instead"]), hide_index=True, width="stretch")

    st.markdown("### Every assumption, in one file (`config.yaml`)")
    tags = config_tags()
    st.dataframe(pd.DataFrame([{"Setting": k, "Value": str(v), "Tag": t, "Note": n}
                               for k, (v, t, n) in tags.items()]), hide_index=True, width="stretch")

    st.markdown("### Data licence")
    st.markdown("Agriculture-Vision may be used **only for non-commercial research**. It may not be posted "
                "publicly: no images in the public repo, the deck or a public video. The model was trained on "
                "it, so the commercial version must be retrained on local images. Details: `docs/DATA_LICENSE.md`.")

    st.markdown("### Sources")
    st.markdown("""
- Chiu et al., *Agriculture-Vision: A Large Aerial Image Database for Agricultural Pattern Analysis*, CVPR 2020
- Agriculture-Vision on the AWS Open Data Registry, and the SHI-Labs GitHub page
- FAO AgriTech Observatory: Agrodrone.kg listing (spraying, 1,200 KGS/ha)
- FAO Family Farming Knowledge Platform: Kyrgyzstan (about 1 million family farms, about 2.7 ha average)
- Kaktus.media: Digital Farmer 2025 exhibition report (Apr 2025)
- 24.kg (Apr 2026) and Economist.kg (Dec 2025): draft drone flight rules
- Economist.kg (8 Oct 2026): sugar beet harvest, about 11,800 ha in Kyrgyzstan
- Economist.kg (30 Oct 2026): 12.65 billion som of subsidised farm loans, about 10,600 borrowers
- scikit-learn `HistGradientBoostingClassifier` documentation
""")
    st.caption("Team: T1 simulation and allocator · T2 data and model · T3 app and integration · "
               "Biz interviews, business case, texts and deck.")
