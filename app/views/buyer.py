"""Buyer dashboard (v3): one season across the buyer's supplier farms.

What the sugar factory's or cluster's manager sees: today's visit list (riskiest and closest first),
which farms have a confirmed problem, which fixes are proven, and how much sooner the problem farms
are reached than with a habit order. Built on kezek/visits.py (T1): demo_farms + run_visits.

Honest label (on screen too): the farms are held-out US fields (Agriculture-Vision) at made-up
positions; the satellite flag is simulated from aerial images; a farm's risk is the AI's mean score
of its photos, standing in for what the buyer knows before a flight.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app import common as K
from kezek.visits import demo_farms, first_day_all_resolved, portfolio_counts, run_visits

DAYS = 40
STATE = {   # state: (label, colour), drawing order bottom to top
    "unscreened": ("Not on the list", K.C["line"]),
    "clear": ("Checked, healthy", K.C["healthy"]),
    "flagged": ("To visit", K.C["likely"]),
    "waiting_proof": ("Problem found, farmer treating", K.C["accent"]),
    "proven": ("Fix proven", K.C["brand"]),
    "escalated": ("Sent to a sprayer", K.C["alert"]),
}
LISTS = {
    "Every farm, riskiest and closest first": "all",
    "Only farms the satellite flags (simulated)": "satellite",
    "Only the riskiest 15%": "top",
}
ORDERS = {"Kezek: risk / (1 + distance)": "kezek", "Nearest first (habit)": "nearest", "Random order": "random"}


def _layout(fig, height, title=None):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=36 if title else 10, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=K.C["ink"], size=13), title=dict(text=title, font=dict(size=14)) if title else None,
                      legend=dict(orientation="h", y=-0.22, x=0, yanchor="top"))
    return fig


@st.cache_data(show_spinner=False)
def season(start: str, order: str, agronomists: int):
    """Run the season once per setting. Returns plain data for the page."""
    df, fake = K.get_scores()
    cfg = K.get_cfg()
    scorer = "model_v3" if cfg.get("kezek_scorer") == "model_v3" else "model"
    data = df if start == "satellite" else df.drop(columns=["satellite_flag"], errors="ignore")
    farms, truth = demo_farms(data, cfg, scorer=scorer)
    if start == "all":
        for f in farms:
            f.status = "flagged"
    risk = {f.id: f.risk for f in farms}
    if order == "nearest":
        for f in farms:
            f.risk = 1.0
    elif order == "random":
        rng = np.random.default_rng(0)
        for f in farms:
            f.risk = float(rng.random())
    s = run_visits(farms, truth, cfg, days=DAYS, agronomists=agronomists)
    states = [s.state_on(d) for d in range(DAYS + 1)]
    visits = {d.day: [(v.farm_id, v.kind, v.priority, v.distance_km, d.outcomes.get(v.farm_id, ""))
                      for v in d.visits] for d in s.days}
    first_check = {}
    for d in s.days:
        for v in d.visits:
            if v.kind == "check":
                first_check.setdefault(v.farm_id, d.day)
    pos = {f.id: (f.x_km, f.y_km) for f in s.farms}
    return {"states": states, "visits": visits, "truth": truth, "pos": pos, "risk": risk,
            "first_check": first_check, "trips": s.sprayer_trips, "resolved": first_day_all_resolved(s),
            "final": portfolio_counts(s.farms), "fake": fake, "scorer": scorer}


def reached_curve(S) -> list[float]:
    """Share of truly stressed farms that had their first drone check by the end of each day."""
    sick = [f for f, t in S["truth"].items() if t]
    if not sick:
        return [0.0] * (DAYS + 1)
    return [sum(1 for f in sick if S["first_check"].get(f, DAYS + 99) <= d) / len(sick) for d in range(DAYS + 1)]


def day_reaching(curve, share) -> int | None:
    return next((d for d, v in enumerate(curve) if v >= share), None)


def map_figure(S, day: int) -> go.Figure:
    """Farms coloured by state, today's visits ringed. Play runs the whole season."""
    ids = list(S["pos"])
    xs = {f: S["pos"][f][0] for f in ids}
    ys = {f: S["pos"][f][1] for f in ids}

    def traces(d):
        st_ = S["states"][d]
        out = []
        for key, (label, col) in STATE.items():
            fs = [f for f in ids if st_[f] == key]
            out.append(go.Scatter(x=[xs[f] for f in fs], y=[ys[f] for f in fs], mode="markers", name=label,
                                  marker=dict(size=13 if key != "unscreened" else 9, color=col,
                                              line=dict(width=0)),
                                  text=[f"Farm {f}<br>{label}<br>risk {S['risk'][f]:.2f}" for f in fs],
                                  hoverinfo="text"))
        today = [v[0] for v in S["visits"].get(d, [])]
        lx, ly = [], []
        for f in today:
            lx += [0, xs[f], None]
            ly += [0, ys[f], None]
        out.append(go.Scatter(x=lx, y=ly, mode="lines", name="Today's trips",
                              line=dict(color=K.C["drone"], width=1, dash="dot"), hoverinfo="skip"))
        out.append(go.Scatter(x=[xs[f] for f in today], y=[ys[f] for f in today], mode="markers",
                              name="Visited today", marker=dict(size=22, color="rgba(0,0,0,0)",
                                                                line=dict(width=2, color=K.C["drone"])),
                              hoverinfo="skip"))
        return out

    base = go.Scatter(x=[0], y=[0], mode="markers+text", name="Base", text=["Base"], textposition="top center",
                      marker=dict(size=14, symbol="square", color=K.C["ink"]), hoverinfo="skip")
    fig = go.Figure(data=traces(day) + [base],
                    frames=[go.Frame(data=traces(d), name=str(d), traces=list(range(len(STATE) + 2)))
                            for d in range(DAYS + 1)])
    r = max(max(abs(v) for v in xs.values()), max(abs(v) for v in ys.values())) + 4
    fig.update_xaxes(range=[-r, r], title="km east of base", zeroline=False, gridcolor=K.C["panel"])
    fig.update_yaxes(range=[-r, r], title="km north", zeroline=False, gridcolor=K.C["panel"],
                     scaleanchor="x", scaleratio=1)
    fig.update_layout(
        updatemenus=[dict(type="buttons", showactive=False, x=0, y=1.17, xanchor="left", yanchor="top",
                          direction="left", pad=dict(t=0, r=6),
                          buttons=[dict(label="Play season", method="animate",
                                        args=[None, dict(frame=dict(duration=300, redraw=False),
                                                         transition=dict(duration=0), fromcurrent=True)]),
                                   dict(label="Pause", method="animate",
                                        args=[[None], dict(frame=dict(duration=0, redraw=False),
                                                           mode="immediate")])])],
        sliders=[dict(active=day, x=0.3, len=0.7, y=1.19, yanchor="top",
                      currentvalue=dict(prefix="Map: day ", font=dict(size=13), xanchor="right"),
                      pad=dict(t=0, b=0),
                      steps=[dict(label=str(d), method="animate",
                                  args=[[str(d)], dict(mode="immediate", frame=dict(duration=0, redraw=False),
                                                       transition=dict(duration=0))])
                             for d in range(DAYS + 1)])])
    fig = _layout(fig, 600)
    fig.update_layout(margin=dict(t=110))
    return fig


def render():
    K.style()
    K.header("Buyer dashboard",
             "One season across a buyer's supplier farms: who to visit today, what was found, what was fixed.",
             "This is the screen for the sugar factory's or cotton cluster's manager. Every morning Kezek ranks "
             "the farms (riskiest and closest first), the agronomist flies the drones over the top of the list, "
             "farmers with a confirmed problem get a free alert, and a week later a proof flight checks the fix. "
             "<b>Demo portfolio:</b> held-out US fields at made-up positions around a base; the satellite flag "
             "is simulated from aerial images; a farm's risk is the AI's average score of its photos, standing "
             "in for what the buyer knows before a flight (past problem farms, farmer calls).")

    cfg = K.get_cfg()
    c1, c2, c3 = st.columns([1.4, 1.2, 1], gap="large")
    with c1:
        start = LISTS[st.selectbox("Who is on the visit list", list(LISTS), key="buy_list")]
    with c2:
        order = ORDERS[st.selectbox("Order of visits", list(ORDERS), key="buy_order")]
    with c3:
        agr = st.slider("Agronomists", 1, 3, 1, key="buy_agr",
                        help=f"Each visits {cfg.get('farms_per_day', 8)} farms a day (config: visits.farms_per_day)")
    S = season(start, order, agr)
    if S["fake"]:
        st.warning("FAKE scores: the dashboard shows the format only.")
    day = st.slider("Day of the season", 0, DAYS, 10, key="buy_day")

    st_ = S["states"][day]
    n = len(st_)
    alerted = sum(1 for d in range(1, day + 1) for v in S["visits"].get(d, []) if v[4] == "alerted")
    proven = sum(1 for s in st_.values() if s == "proven")
    waiting = sum(1 for s in st_.values() if s == "waiting_proof")
    todo = sum(1 for s in st_.values() if s == "flagged")
    cards = [K.stat("Farms in the portfolio", n, body="held-out fields, one per farm"),
             K.stat(f"Problems found by day {day}", alerted, body="farmers alerted after a drone check", delay=.1),
             K.stat("Fixes proven", proven, body="second flight confirmed the fix", delay=.2),
             K.stat("Waiting for proof", waiting, body="farmer treating, proof flight due", delay=.3),
             K.stat("Still to visit", todo, body=f"{len(S['visits'].get(day + 1, []))} on tomorrow's list", delay=.4)]
    for col, html in zip(st.columns(5, gap="medium"), cards):
        with col:
            st.markdown(html, unsafe_allow_html=True)
    st.write("")

    left, right = st.columns([1.5, 1], gap="large")
    with left:
        st.markdown("#### The season on a map")
        st.plotly_chart(map_figure(S, day), width="stretch", key=f"buy_map_{start}_{order}_{agr}")
        st.caption("Press Play season to watch all 40 days, or drag the slider. Circles: farms today's "
                   "agronomist visits; dotted lines: trips from the base.")
    with right:
        st.markdown(f"#### Visit list, day {max(day, 1)}")
        rows = S["visits"].get(max(day, 1), [])
        words = {"alerted": "Problem: farmer alerted", "cleared": "Healthy", "proven": "Fix proven",
                 "alert_again": "Not fixed: alert again", "escalated": "To sprayer"}
        if rows:
            st.dataframe(pd.DataFrame([{"#": i + 1, "Farm": f, "Flight": "Proof" if k == "proof" else "Check",
                                        "Priority": round(p, 3), "km": round(dkm, 1), "Result": words.get(o, o)}
                                       for i, (f, k, p, dkm, o) in enumerate(rows)]),
                         hide_index=True, width="stretch", height=330)
        else:
            st.info("Nothing left to visit: every farm on the list is checked and every fix is proven.")
        st.markdown(f"<div class='kz-note'>Priority = risk / (1 + distance / {cfg.get('km_per_unit', 10):g} km). "
                    f"Proof flights come {cfg.get('proof_wait_days', 7)} days after the alert. After "
                    f"{cfg.get('max_fix_rounds', 2)} failed fixes a farm goes to a sprayer, grouped into trips "
                    f"with farms within {cfg.get('sprayer_batch_radius_km', 5):g} km.</div>", unsafe_allow_html=True)

    st.markdown("#### Farms in each state, day by day")
    fig = go.Figure()
    for key, (label, col) in STATE.items():
        fig.add_trace(go.Scatter(x=list(range(DAYS + 1)), y=[sum(1 for s in S["states"][d].values() if s == key)
                                                            for d in range(DAYS + 1)],
                                 name=label, stackgroup="one", mode="lines", line=dict(width=0.5, color=col),
                                 fillcolor=col))
    fig.add_vline(x=day, line=dict(color=K.C["ink"], width=1, dash="dot"))
    fig.update_xaxes(title="Day", gridcolor=K.C["panel"])
    fig.update_yaxes(title="Farms", gridcolor=K.C["panel"])
    st.plotly_chart(_layout(fig, 320), width="stretch")
    done = S["resolved"]
    st.caption((f"Every farm on the list is resolved by day {done}." if done else
                f"Not every farm is resolved within {DAYS} days with {agr} agronomist(s).")
               + f" Sprayer trips needed: {len(S['trips'])}.")

    st.markdown("#### Comparison: how soon are the problem farms reached?")
    curves = {name: reached_curve(season(start, o, agr)) for name, o in ORDERS.items()}
    colours = {"kezek": K.C["brand"], "nearest": K.C["sweep"], "random": K.C["ndvi"]}
    a, b = st.columns([1.5, 1], gap="large")
    with a:
        fig = go.Figure()
        for name, o in ORDERS.items():
            fig.add_trace(go.Scatter(x=list(range(DAYS + 1)), y=[100 * v for v in curves[name]], name=name,
                                     mode="lines", line=dict(color=colours[o], width=3 if o == "kezek" else 2)))
        fig.update_xaxes(title="Day", gridcolor=K.C["panel"])
        fig.update_yaxes(title="Problem farms reached (%)", range=[0, 102], gridcolor=K.C["panel"])
        st.plotly_chart(_layout(fig, 340), width="stretch")
    with b:
        sick = sum(S["truth"].values())
        k80 = {name: day_reaching(c, 0.8) for name, c in curves.items()}
        kz, nr = k80[list(ORDERS)[0]], k80[list(ORDERS)[1]]
        if kz is not None and nr is not None:
            st.markdown(K.stat("80% of problem farms reached by", kz, prefix="day ", vs=f"vs day {nr} nearest first",
                               body=f"{sick} of {n} farms truly have a problem (at least half their photos "
                                    f"labelled stressed). Same farms, same agronomists, only the order changes."),
                        unsafe_allow_html=True)
        bars = "".join(K.bar(1 - (k80[nm] or DAYS) / DAYS, colours[o], nm,
                             f"day {k80[nm]}" if k80[nm] is not None else f"after day {DAYS}", 0.12 * i)
                       for i, (nm, o) in enumerate(ORDERS.items()))
        st.markdown("<div class='kz-kicker' style='margin-top:1rem'>Day 80% are reached (longer bar = sooner)"
                    "</div>" + bars, unsafe_allow_html=True)

    st.write("")
    st.markdown("<div class='kz-note'><b>What is real and what is not.</b> Real: the photos, the labels and the "
                f"AI scores ({'v3 model' if S['scorer'] == 'model_v3' else 'v2 model'}) of "
                "held-out Agriculture-Vision fields. Made up: the farm positions, distances and the share of fixes "
                "that work (config.yaml, section visits, all tagged assumption). The satellite flag is simulated "
                "from aerial images and was no better than random on our test fields, so Kezek uses it only as one "
                "input to the list, never as proof.</div>", unsafe_allow_html=True)
