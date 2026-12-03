"""Business case: who pays, what it costs, who else is out there, how it scales."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app import common as K


def tagged_slider(raw, key, label, lo, hi, step):
    e = raw[key]
    v = st.slider(label, lo, hi, e["value"], step=step, key=f"biz_{key}")
    st.caption(f"Tag: **{e['tag']}** · {e['note']}")
    return v


def render():
    K.style()
    raw = K.get_raw_config().get("cost", {})
    K.eyebrow("Business case")
    st.markdown("## Operators fly, cooperatives pay per hectare, Kezek charges a software fee")
    K.lede("Kezek is software. It runs on drones that operators already own, so a cooperative never has "
           "to buy hardware. Every number on this page is tagged <b>cited</b> (with a source) or "
           "<b>assumption</b> (to be replaced by interview answers).")

    st.markdown("### Cost to a cooperative, per hectare per season")
    col_a, col_b = st.columns([1.1, 1], gap="large")
    with col_a:
        hectares = tagged_slider(raw, "hectares", "Hectares per cooperative", 5, 500, 5)
        inspections = tagged_slider(raw, "inspections_per_season", "Inspections per season", 1, 12, 1)
        op_cost = tagged_slider(raw, "operator_cost_kgs_per_ha",
                                "Operator cost per hectare per inspection (KGS)", 0, 1500, 25)
        fee = tagged_slider(raw, "kezek_fee_kgs_per_ha_season", "Kezek fee per hectare per season (KGS)",
                            0, 1000, 10)
    with col_b:
        per_ha = inspections * op_cost + fee
        st.metric("Cooperative cost per hectare per season", f"{per_ha:,.0f} KGS")
        st.metric("Whole cooperative per season", f"{per_ha * hectares:,.0f} KGS")
        st.metric("Kezek revenue from this cooperative", f"{fee * hectares:,.0f} KGS / season")
        anchor = raw["agrodrone_spraying_kgs_per_ha"]
        st.markdown(f"<div class='kz-note'><b>Price anchor ({anchor['tag']}):</b> Agrodrone.kg charges "
                    f"{anchor['value']:,} KGS per hectare for spraying only, and lists no inspection "
                    f"service ({anchor['note']}).</div>", unsafe_allow_html=True)
        st.caption("Formula: inspections x operator cost + Kezek fee. No savings figure is shown: "
                   "we have not measured one. Finding stress sooner is how savings would happen; "
                   "the pilot measures it.")

    st.markdown("### Scale scenario (illustration, every input is an assumption)")
    s1, s2, s3 = st.columns(3)
    coops = s1.slider("Cooperatives using Kezek", 1, 200, 20, key="biz_coops")
    ha = s2.slider("Average hectares each", 10, 500, int(raw["hectares"]["value"]), 10, key="biz_ha")
    fee2 = s3.slider("Fee per hectare per season (KGS)", 50, 600, int(raw["kezek_fee_kgs_per_ha_season"]["value"]),
                     10, key="biz_fee")
    st.metric("Kezek software revenue per season", f"{coops * ha * fee2:,.0f} KGS",
              f"{coops * ha:,} hectares covered", delta_color="off", **K.NOARROW)

    st.markdown("### Who else is out there")
    st.dataframe(pd.DataFrame([
        {"Option": "Walking every plot", "What it does": "Agronomist visits plots one by one",
         "Gap Kezek fills": "Slow: stress is found late", "Source": "Plan research; confirm in interviews"},
        {"Option": "Free satellite greenness maps", "What it does": "NDVI maps every few days, about 10 m pixels",
         "Gap Kezek fills": "Coarse for 2-3 ha plots; clouds; greenness alone ranked worse than random on our test fields",
         "Source": "E2 (our measurement)"},
        {"Option": "Agrodrone.kg", "What it does": "Drone spraying, 1,200 KGS/ha",
         "Gap Kezek fills": "No inspection service listed: a partner, not a rival", "Source": "FAO AgriTech Observatory (cited)"},
        {"Option": "Drone makers and mapping software (e.g. DJI, Pix4Dfields, Sentera)",
         "What it does": "Sell drones, sensors and field maps", "Gap Kezek fills":
         "They map whole fields; Kezek decides which of many small plots to check first, across several drones",
         "Source": "Company product pages; we do not claim nobody else does this"},
    ]), hide_index=True, width="stretch")
    st.caption("Context: FAO counts about 1 million small family farms in Kyrgyzstan, about 2.7 ha on average "
               "(FAO Family Farming Knowledge Platform). At the Digital Farmer 2025 forum in Bishkek, the "
               "agriculture minister said drones with AI can find weeds and weaker crops (Kaktus.media).")

    st.markdown("### Why it can work here")
    a, b, c = st.columns(3)
    with a:
        K.card("No new hardware for farmers", "Operators already fly drones for spraying. Kezek adds an "
               "inspection service to drones they own.")
    with b:
        K.card("Works offline", "Everything runs on a laptop in the field. No cloud, no internet, "
               "no data leaves the cooperative.")
    with c:
        K.card("Fits the rules", "Draft civil-aviation rules require registered drones, certified "
               "operators and flight approval. Partnering with a licensed operator handles that.")

    st.markdown("### Roadmap")
    st.dataframe(pd.DataFrame([
        {"Step": "1. Pilot", "What": "One operator, one cooperative, one season. Collect local photos with "
         "agronomist labels.", "Proves": "Stress found sooner in real fields; willingness to pay"},
        {"Step": "2. Retrain", "What": "Train the model on Kyrgyz crops (cotton, wheat, potatoes...).",
         "Proves": "The AI works on local data (and is ours to sell: the US dataset is research-only)"},
        {"Step": "3. Real drones", "What": "Companion computer + mesh radio on the operator's drones; "
         "the planner runs on board.", "Proves": "Coordination survives real radio loss"},
        {"Step": "4. Wider", "What": "Satellite pre-screening to pick which fields to fly; more "
         "operators; neighbouring Central Asian countries.", "Proves": "Scale"},
    ]), hide_index=True, width="stretch")
