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

    st.markdown("### Market size: TAM, SAM, SOM")
    p = float(v(raw, "price_usd_per_ha_season"))
    beet, loans, chk = v(raw, "kg_sugar_beet_ha"), v(raw, "kg_farm_loans"), v(raw, "loan_check_usd")
    uz = v(raw, "uz_cluster_cotton_ha")
    market_rings(raw, p, beet, uz, loans, chk)

    st.markdown("#### The ladder: from one buyer to the region")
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
    top = max(h * p + extra for _, h, extra in years)
    st.markdown("".join(K.bar((h * p + extra) / top, K.C["brand"], name, usd(h * p + extra), 0.15 * i)
                        for i, (name, h, extra) in enumerate(years)), unsafe_allow_html=True)
    st.caption(f"Revenue = hectares x {usd(p)} (+ bank loan checks in year 3). "
               f"Drones = hectares / {hpd:,} ha per drone, rounded up.")

    st.markdown("### Who else is out there")
    H = K.headline_numbers()
    e2, sat = H["e2"], K.satellite_screen()
    sat_txt = (f" A simulated 10 m satellite screen picked stressed plots {sat['precision']:.0%} of the time, "
               f"no better than random ({sat['stressed_share']:.0%})." if sat else "")
    ai_txt = (f"The AI is right {e2['prec_model']:.0%} of the time on its top picks vs {e2['prec_ndvi']:.0%} "
              "for NDVI alone (E2, held-out US fields)" if e2 else "The AI is tested on held-out fields (E2)")
    st.table(pd.DataFrame([
        {"Who": "Satellite services (EOS, OneSoil)", "What they do": "NDVI maps from space",
         "What they miss": "Low NDVI is often bare soil, not a sick crop (NDVI alone ranked worse than random "
                           "on our test photos, E2)." + sat_txt + " No one goes to check, and no one proves the fix"},
        {"Who": "Drone spraying (Agrodrone.kg)", "What they do": "Spray whole fields, about 1,200 KGS/ha",
         "What they miss": "Spray everywhere, often after the damage. No diagnosis, no check that it worked. "
                           "A partner: Kezek sends them only the farms that need spraying, grouped into trips"},
        {"Who": "Agronomist on foot", "What they do": "Checks fields by eye",
         "What they miss": "A few farms a day, picked by habit; no record the company can see"},
        {"Who": "Kezek", "What they do": "Prioritizes the day's farms, drones and AI find the exact spot, the "
                                         "farmer gets a free alert, a second flight proves the fix",
         "What they miss": "Paid by the company that needs the harvest, drones included. " + ai_txt},
    ]).set_index("Who"))
    comparison_matrix()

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

    why_now()
    moat(H)

    st.markdown("### Roadmap")
    st.table(pd.DataFrame([
        {"Step": "1. First drones", "What": "Build three Kezek drones: airframe, flight controller "
         "(ArduPilot/PX4), Kezek computer, RGB + near-infrared camera, mesh radio.",
         "Proves": "The planner runs on board; coordination survives real radio loss"},
        {"Step": "2. Paid pilot", "What": "One buyer, 2,000 ha, one season: daily visit list, drone checks, "
         "farmer alerts, proof flights. Collect local photos with agronomist labels.",
         "Proves": "Saved harvest, real fix rate, willingness to pay"},
        {"Step": "3. Retrain", "What": "Train the model on local crops (beet, cotton) with the soil-robust "
         "features.", "Proves": "The AI works on local data (the US dataset is research-only)"},
        {"Step": "4. Scale", "What": "All Kyrgyz sugar beet, then Uzbek cotton clusters, then bank loan checks.",
         "Proves": "From $10,000 to about $764,000 a year in three years"},
    ]).set_index("Step"))


def market_rings(raw, p, beet, uz, loans, chk):
    """TAM / SAM / SOM as three nested circles (not to scale) next to the three numbers, counting up."""
    tam = v(raw, "world_cropland_ha") * p
    sam = v(raw, "central_asia_cropland_ha") * p
    som = (beet + round(uz * 0.1)) * p + loans * chk          # the Year 3 revenue of the plan below

    def short(x):
        return (x / 1e9, "B") if x >= 1e9 else ((x / 1e6, "M") if x >= 1e6 else (x / 1e3, "k"))

    rings = [("TAM", tam, 340, K.C["line"], K.C["ink"], 0.0),
             ("SAM", sam, 230, "#B9CDB9", K.C["ink"], 0.25),
             ("SOM", som, 120, K.C["brand"], "#FFFFFF", 0.5)]
    html = "<div class='kz-rings'>"
    for name, x, size, bg, fg, d in rings:
        n, unit = short(x)
        html += (f"<div class='kz-ring' style='width:{size}px;height:{size}px;background:{bg};color:{fg};"
                 f"animation-delay:{d:.2f}s'><span>{name}<b>{K.count(n, unit, '$')}</b></span></div>")
    html += "</div><p style='text-align:center;color:#56655C;font-size:.85rem'>Circles not to scale.</p>"
    c1, c2 = st.columns([1, 1.2], gap="large")
    with c1:
        st.markdown(html, unsafe_allow_html=True)
    with c2:
        n, u = short(tam)
        st.markdown(K.stat("TAM · Total addressable market", n, u, prefix="$",
                           body=f"All the world's cropland ({v(raw, 'world_cropland_ha') / 1e9:.1f} billion ha) "
                                f"x {usd(p)} per hectare. The ceiling if every farm used a service like Kezek."),
                    unsafe_allow_html=True)
        n, u = short(sam)
        st.markdown(K.stat("SAM · Serviceable available market", n, u, prefix="$", delay=0.15,
                           body=f"Cropland of the five Central Asian countries "
                                f"({v(raw, 'central_asia_cropland_ha') / 1e6:.1f} million ha) x {usd(p)}: the part "
                                f"our product, price and team can reach."), unsafe_allow_html=True)
        n, u = short(som)
        st.markdown(K.stat("SOM · Serviceable obtainable market", n, u, prefix="$", delay=0.3,
                           body="What we plan to win by Year 3: all Kyrgyz sugar beet, 10% of Uzbek cotton "
                                "cluster land and bank loan checks (the Year 3 revenue below)."),
                    unsafe_allow_html=True)
    st.caption(f"TAM: {tag_note(raw, 'world_cropland_ha')} · SAM: {tag_note(raw, 'central_asia_cropland_ha')} · "
               f"Price: {tag_note(raw, 'price_usd_per_ha_season')}")


def comparison_matrix():
    """Side by side: who does each step of the job. Words, not icons."""
    Y, P, N = "<span class='kz-yes'>Yes</span>", "<span class='kz-part'>Partly</span>", "<span class='kz-no'>No</span>"
    cols = ["Finds the exact spot", "Checks on the ground", "Free alert to the farmer", "Proves the fix worked",
            "One contract, many farms"]
    rows = [("Kezek", [Y, Y, Y, Y, Y], True),
            ("Satellite services", [N, N, P, N, P], False),
            ("Drone spraying", [N, P, N, N, N], False),
            ("Agronomist on foot", [P, Y, Y, P, P], False)]
    head = "".join(f"<th>{c}</th>" for c in cols)
    body = "".join(f"<tr class='{'kz-us' if us else ''}'><td>{who}</td>" + "".join(f"<td>{x}</td>" for x in xs)
                   + "</tr>" for who, xs, us in rows)
    st.markdown(f"<div class='kz-card' style='overflow-x:auto'><table class='kz-matrix'><tr><th></th>{head}</tr>"
                f"{body}</table></div>", unsafe_allow_html=True)
    st.caption("Our reading of public product pages; Partly = some products or some of the time.")


def why_now():
    st.write("")
    st.markdown("### Why now")
    a, b, c = st.columns(3)
    with a:
        K.card("Images and AI got cheap", "Sentinel-2 satellite images are free, and a small computer on a drone "
               "can now run an AI model in a fraction of a second. Five years ago this needed a server.")
    with b:
        K.card("Drone rules are being written", "Kyrgyzstan's draft civil-aviation rules (2025-26) set up drone "
               "registration, operator certificates and flight approval. A team that follows them from day one "
               "is ready when they pass.")
    with c:
        K.card("Buyers carry the risk", "Uzbek cotton clusters and Kyrgyz sugar factories contract and finance "
               "hundreds of supplier farms. When a field fails, they lose the harvest they paid for.")


def moat(H):
    st.write("")
    st.markdown("### Moat: what is hard to copy")
    e3 = H.get("e3") or {}
    radio = (f" In simulation, drones still found {e3['Link loss, hybrid']:.0%} of problem plots when the ground "
             f"link dropped, vs {e3['Link loss, central-only']:.0%} for central control (E3)."
             if e3.get("Link loss, hybrid") is not None else "")
    a, b, c = st.columns(3)
    with a:
        K.card("Local before-and-after data", "Every proof flight adds a labelled pair of photos: the problem and "
               "the same spot after the fix, on local crops and soil. No public dataset has this for Central Asia, "
               "and the AI gets better with every season.")
    with b:
        K.card("Buyer contracts", "One contract covers all of a buyer's supplier farms. Once its agronomists plan "
               "their day in Kezek and the season history lives there, switching is costly.")
    with c:
        K.card("Drone coordination software", "Drones share the work over a mesh radio and keep going when the "
               "signal is poor, which is normal in mountain valleys." + radio)
