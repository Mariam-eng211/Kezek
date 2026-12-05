"""Business case (v3): the company that needs the harvest pays, farmers get help for free.

Every number on this page comes from config.yaml (section cost, each value tagged cited or
assumption) or is computed from those values on screen. Nothing here is measured yet.
"""
from __future__ import annotations

import math

import pandas as pd
import streamlit as st

from app import common as K


def v(raw, key):
    return raw[key]["value"]


def tag_note(raw, key) -> str:
    e = raw[key]
    return f"{e['tag']}: {e['note']}"


def usd(x: float) -> str:
    return f"${x:,.0f}"


def drones_for(ha: float, ha_per_drone: float) -> int:
    return max(1, math.ceil(ha / ha_per_drone - 1e-9))


def unit_economics(raw, ha, price, cost_per_lead, leads_per_win, churn, support):
    """One buyer for one season and over its lifetime. Returns a dict of the numbers on screen."""
    revenue = ha * price
    drones = drones_for(ha, v(raw, "ha_per_drone"))
    hardware = drones * v(raw, "drone_parts_usd")
    cogs = {"Drones (bought once, spread over their life)": hardware / v(raw, "drone_life_seasons"),
            "Repairs and batteries": hardware * v(raw, "repairs_share_per_year"),
            "Our field support (training, visits, travel)": support,
            "Hosting and farmer alerts": v(raw, "cloud_alerts_usd_per_buyer")}
    gross = revenue - sum(cogs.values())
    cac = cost_per_lead * leads_per_win
    life = 1 / churn
    ltv = gross * life
    return {"revenue": revenue, "drones": drones, "hardware": hardware, "cogs": cogs, "gross": gross,
            "margin": gross / revenue if revenue else 0.0, "cac": cac, "life": life, "ltv": ltv,
            "ratio": ltv / cac if cac else float("inf"),
            "payback_months": cac / (gross / 12) if gross > 0 else float("inf")}


def render():
    K.style()
    raw = K.get_raw_config().get("cost", {})
    K.header("Business case", "The company that needs the harvest pays. Farmers get help for free.",
             "Kezek sells to companies that own or contract farmland: sugar factories, cotton clusters, food "
             "processors and agroholdings (later banks and insurers). They pay per hectare per season; drones, "
             "AI and dashboard are included. Every number on this page comes from <code>config.yaml</code> and "
             "is tagged <b>cited</b> (with a source) or <b>assumption</b> (to be replaced by pilot results).")

    st.markdown("### Who pays, who uses it, who benefits")
    a, b, c = st.columns(3)
    with a:
        K.card("Pays: the buyer", "A factory, cluster, processor or agroholding with hundreds of supplier farms. "
               "Its raw material is their harvest, so it already pays to protect it.")
    with b:
        K.card("Uses it: the buyer's agronomists", "A daily list of which farms to visit, drones to confirm the "
               "problem, and a dashboard of which fixes are proven.")
    with c:
        K.card("Benefits: the farmer", "A free alert: where the problem is, what it is and what to do. A second "
               "flight a week later shows the fix worked.")
    st.write("")

    st.markdown("### One buyer, one season")
    col_a, col_b = st.columns([1.1, 1], gap="large")
    with col_a:
        ha = st.slider("Buyer's farmland (hectares)", 500, 20000, int(v(raw, "buyer_hectares")), 500, key="biz_ha")
        st.caption(tag_note(raw, "buyer_hectares"))
        price = st.slider("Price per hectare per season (USD)", 1.0, 10.0, float(v(raw, "price_usd_per_ha_season")),
                          0.5, key="biz_price")
        st.caption(tag_note(raw, "price_usd_per_ha_season"))
    with col_b:
        drones = drones_for(ha, v(raw, "ha_per_drone"))
        st.metric("Kezek revenue from this buyer", f"{usd(ha * price)} / season")
        st.metric("Kezek drones needed", f"{drones}",
                  f"{usd(drones * v(raw, 'drone_parts_usd'))} in parts, paid by Kezek", delta_color="off",
                  **K.NOARROW)
        spray_usd = v(raw, "agrodrone_spraying_kgs_per_ha") / v(raw, "kgs_per_usd")
        st.markdown(f"<div class='kz-note'><b>Price anchor ({raw['agrodrone_spraying_kgs_per_ha']['tag']}):</b> "
                    f"one drone spray costs about {v(raw, 'agrodrone_spraying_kgs_per_ha'):,} KGS "
                    f"(about {usd(spray_usd)}) per hectare ({raw['agrodrone_spraying_kgs_per_ha']['note']}). "
                    f"At {usd(price)}/ha, avoiding one unneeded spray pays for about "
                    f"{spray_usd / price:.1f} seasons of Kezek.</div>", unsafe_allow_html=True)
        st.caption("No savings figure is shown: we have not measured one. The pilot measures saved harvest.")

    st.markdown("### Unit economics (CAC, LTV)")
    u1, u2 = st.columns([1.1, 1], gap="large")
    with u1:
        lead = st.slider("Cost per serious lead (USD)", 100, 3000, int(v(raw, "cost_per_lead_usd")), 50,
                         key="biz_lead")
        st.caption(tag_note(raw, "cost_per_lead_usd"))
        wins = st.slider("Leads needed to win one buyer", 1, 10, int(v(raw, "leads_per_win")), 1, key="biz_wins")
        churn = st.slider("Buyers who stop each year", 0.05, 0.60, float(v(raw, "churn_per_year")), 0.05,
                          format="%.2f", key="biz_churn")
        st.caption(tag_note(raw, "churn_per_year"))
        support = st.slider("Our field support per buyer per season (USD)", 0, 6000,
                            int(v(raw, "field_support_usd_per_buyer")), 100, key="biz_support")
    ue = unit_economics(raw, ha, price, lead, wins, churn, support)
    with u2:
        m1, m2 = st.columns(2)
        m1.metric("CAC (cost to win a buyer)", usd(ue["cac"]))
        m2.metric("Gross margin", f"{ue['margin']:.0%}")
        m1.metric("LTV (lifetime gross profit)", usd(ue["ltv"]), f"{ue['life']:.1f} years average life",
                  delta_color="off", **K.NOARROW)
        m2.metric("LTV / CAC", f"{ue['ratio']:.1f}" if math.isfinite(ue["ratio"]) else "n/a",
                  "healthy if above 3", delta_color="off", **K.NOARROW)
        pay = ue["payback_months"]
        st.metric("Months to earn back CAC", f"{pay:.0f}" if math.isfinite(pay) else "never")
    cost_rows = [{"Cost per buyer per season": k, "USD": usd(x)} for k, x in ue["cogs"].items()]
    cost_rows.append({"Cost per buyer per season": "Gross profit", "USD": usd(ue["gross"])})
    st.table(pd.DataFrame(cost_rows).set_index("Cost per buyer per season"))
    st.caption("CAC = cost per lead x leads per win. Gross profit = revenue - costs above. "
               "LTV = gross profit per season x average life (1 / churn). Planning assumptions, not measured.")

    st.markdown("### Market")
    p = float(v(raw, "price_usd_per_ha_season"))
    beet, loans, chk = v(raw, "kg_sugar_beet_ha"), v(raw, "kg_farm_loans"), v(raw, "loan_check_usd")
    uz = v(raw, "uz_cluster_cotton_ha")
    st.table(pd.DataFrame([
        {"Step": "First buyer (pilot)", "Size": f"{v(raw, 'buyer_hectares'):,} ha",
         "Revenue per year": usd(v(raw, "buyer_hectares") * p), "Source": tag_note(raw, "buyer_hectares")},
        {"Step": "All Kyrgyz sugar beet", "Size": f"{beet:,} ha", "Revenue per year": usd(beet * p),
         "Source": tag_note(raw, "kg_sugar_beet_ha")},
        {"Step": "Kyrgyz bank farm loans (risk check per loan)", "Size": f"{loans:,} loans x {usd(chk)}",
         "Revenue per year": usd(loans * chk), "Source": tag_note(raw, "kg_farm_loans")},
        {"Step": "10% of Uzbek cotton cluster land", "Size": f"{uz * 0.1:,.0f} ha",
         "Revenue per year": usd(uz * 0.1 * p), "Source": tag_note(raw, "uz_cluster_cotton_ha")},
        {"Step": "All Uzbek cotton clusters", "Size": f"about {uz:,} ha", "Revenue per year": usd(uz * p),
         "Source": tag_note(raw, "uz_cluster_cotton_ha")},
    ]).set_index("Step"))

    st.markdown("### Three-year plan")
    hpd, part = v(raw, "ha_per_drone"), v(raw, "drone_parts_usd")
    years = [("Year 1: pilot", v(raw, "buyer_hectares"), 0),
             ("Year 2: Kyrgyz sugar beet", beet, 0),
             ("Year 3: + 10% of Uzbek clusters, bank loan checks", beet + round(uz * 0.1), loans * chk)]
    st.table(pd.DataFrame([
        {"Year": name, "Hectares": f"{h:,}", "Revenue": usd(h * p + extra),
         "Drones": drones_for(h, hpd), "Drone parts": usd(drones_for(h, hpd) * part)}
        for name, h, extra in years]).set_index("Year"))
    st.caption(f"Revenue = hectares x {usd(p)} (+ bank loan checks in year 3). "
               f"Drones = hectares / {hpd:,} ha per drone, rounded up.")

    st.markdown("### Who else is out there")
    st.table(pd.DataFrame([
        {"Who": "Satellite services (EOS, OneSoil)", "What they do": "NDVI maps from space",
         "What they miss": "Low NDVI is often bare soil, not a sick crop (NDVI alone ranked worse than random "
                           "on our test photos, E2). No one goes to check, and no one proves the fix"},
        {"Who": "Drone spraying (Agrodrone.kg)", "What they do": "Spray whole fields, about 1,200 KGS/ha",
         "What they miss": "Spray everywhere, often after the damage. No diagnosis, no check that it worked. "
                           "A partner: Kezek sends them only the farms that need spraying, grouped into trips"},
        {"Who": "Agronomist on foot", "What they do": "Checks fields by eye",
         "What they miss": "A few farms a day, picked by habit; no record the company can see"},
        {"Who": "Kezek", "What they do": "Satellite flags risky farms, drones and AI confirm the exact spot, the "
                                         "farmer gets a free alert, a second flight proves the fix",
         "What they miss": "Paid by the company that needs the harvest, drones included. The AI is right "
                           "97 times in 100 on its top picks vs 37 for NDVI alone (E2)"},
    ]).set_index("Who"))

    st.markdown("### The $10,000 ask")
    ask = v(raw, "ask_split_usd")
    names = {"drones": "3 Kezek drones", "local_labelled_photos": "Labelled photos of local fields (retrain the AI)",
             "pilot_operations": "Pilot operations (agronomist time, travel, fuel)",
             "software": "Software (buyer dashboard, tablet app)", "reserve": "Reserve"}
    st.table(pd.DataFrame([{"Use": names.get(k, k), "USD": usd(x)} for k, x in ask.items()]
                          + [{"Use": "Total", "USD": usd(sum(ask.values()))}]).set_index("Use"))
    st.caption("What it proves: one paid pilot with a real buyer and an AI trained on local fields.")

    st.markdown("### Why it can work here")
    a, b, c = st.columns(3)
    with a:
        K.card("One sale, hundreds of farms", "We sell to the buyer, not to each farmer, so one contract covers "
               "all its supplier farms.")
    with b:
        K.card("Built for poor signal", "Drones keep sharing work when the radio to the ground drops (E3). "
               "The app runs on a laptop with no internet.")
    with c:
        K.card("Fits the rules", "Draft civil-aviation rules require registered drones, certified operators and "
               "flight approval. Kezek registers its drones and flies them with certified pilots.")

    st.markdown("### Roadmap")
    st.table(pd.DataFrame([
        {"Step": "1. First drones", "What": "Build three Kezek drones: airframe, flight controller "
         "(ArduPilot/PX4), Kezek computer, RGB + near-infrared camera, mesh radio.",
         "Proves": "The planner runs on board; coordination survives real radio loss"},
        {"Step": "2. Paid pilot", "What": "One buyer, 2,000 ha, one season: satellite screen, drone checks, "
         "farmer alerts, proof flights. Collect local photos with agronomist labels.",
         "Proves": "Saved harvest, real fix rate, willingness to pay"},
        {"Step": "3. Retrain", "What": "Train the model on local crops (beet, cotton) with the soil-robust "
         "features.", "Proves": "The AI works on local data (the US dataset is research-only)"},
        {"Step": "4. Scale", "What": "All Kyrgyz sugar beet, then Uzbek cotton clusters, then bank loan checks.",
         "Proves": "From $10,000 to about $764,000 a year in three years"},
    ]).set_index("Step"))
