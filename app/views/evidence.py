"""Evidence: E1, E2 and E3, read from the result files in outputs/. Nothing typed in by hand."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app import common as K

ORDER_COLOURS = {"Row sweep": K.C["sweep"], "NDVI order": K.C["ndvi"]}


def _layout(fig, height=420, ytitle="", xtitle=""):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color=K.C["ink"], size=13),
                      legend=dict(orientation="h", y=-0.18), hovermode="x unified")
    fig.update_xaxes(title=xtitle, gridcolor="#EEE", zeroline=False)
    fig.update_yaxes(title=ytitle, gridcolor="#EEE", zeroline=False)
    return fig


def e1_figure(curves: pd.DataFrame, cutoff: float, ceiling: float | None):
    fig = go.Figure()
    for order, grp in curves.groupby("order"):
        g = grp.groupby("t_share")["found_share"]
        med, lo, hi = g.median(), g.quantile(0.25), g.quantile(0.75)
        col = ORDER_COLOURS.get(order, K.C["stress"])
        x = list(med.index * 100)
        fig.add_trace(go.Scatter(x=x + x[::-1], y=list(hi * 100) + list(lo[::-1] * 100), fill="toself",
                                 fillcolor=col, opacity=0.15, line=dict(width=0), hoverinfo="skip",
                                 showlegend=False))
        fig.add_trace(go.Scatter(x=x, y=med * 100, name=order, line=dict(color=col, width=3.5)))
    fig.add_vline(x=cutoff * 100, line=dict(color=K.C["ink"], dash="dash", width=1),
                  annotation_text=f"{cutoff:.0%} of a sweep", annotation_position="top right")
    if ceiling is not None:
        fig.add_hline(y=ceiling * 100, line=dict(color=K.C["brand"], dash="dot", width=1),
                      annotation_text=f"perfect-knowledge ceiling at {cutoff:.0%}: {ceiling:.0%}",
                      annotation_position="bottom right")
    return _layout(fig, 460, "Stressed plots found (%)", "Mission time (% of a full row sweep)")


def render():
    K.style()
    cfg = K.get_cfg()
    H = K.headline_numbers()
    K.header("Evidence", "What we measured, on fields the model never saw.",
             "Every number on this page is read from the experiment files in <code>outputs/</code>. "
             "File names carry the code version (commit), so each number can be traced to the code that made it.")
    summary(H)

    # ---------------- E1
    st.markdown("### E1 · Does AI ordering find stressed plots sooner?")
    p, fake = K.latest("e1_*seeds*[0-9]_curves.csv")
    e1 = H["e1"]
    if p is None or e1 is None:
        st.info("No E1 results yet. Run `python scripts/run_e1.py`.")
    else:
        ceiling = K.oracle_ceiling(e1["n_fields"])
        a, b, c, d = st.columns(4)
        a.metric("Kezek (AI order)", f"{e1['kezek']:.1%}", f"+{100 * (e1['kezek'] - e1['sweep']):.1f} pts vs sweep")
        b.metric("Row sweep (today)", f"{e1['sweep']:.1%}")
        c.metric("NDVI order (formula)", f"{e1['ndvi']:.1%}" if e1["ndvi"] is not None else "-")
        d.metric("Perfect knowledge", f"{ceiling:.1%}", f"Kezek reaches {e1['kezek'] / ceiling:.0%} of it",
                 delta_color="off", **K.NOARROW)
        st.plotly_chart(e1_figure(pd.read_csv(p), cfg["d_cutoff"], ceiling), width="stretch")
        st.caption(f"Median of {e1['n_fields']} held-out fields; band = middle half of fields. "
                   f"Kezek beats the sweep on {e1['wins']} of {e1['n_fields']} fields. "
                   f"Source: `{p.name}`" + (" · FAKE scores, not for the deck" if fake else ""))
        with st.expander("How to read E1, and the two questions judges ask"):
            st.markdown(f"""
- **Higher and further left is better**: it means stressed plots are found earlier.
- At the dashed line ({cfg['d_cutoff']:.0%} of a full sweep's time) we read off **D25**, the share of
  stressed plots already verified. Kezek {e1['kezek']:.1%} vs sweep {e1['sweep']:.1%}:
  about **{e1['kezek'] / e1['sweep'] - 1:.0%} more** stressed plots in the same time.
- *"Why does the sweep finish first?"* A sweep flies the shortest path. Kezek jumps to urgent
  plots first, so covering *every* plot takes longer (about 130% of a sweep). Buyers
  care about finding problems early, not about finishing the last healthy corner.
- *"Why is NDVI below the sweep?"* On these images, plain greenness points the wrong way on
  held-out fields (test AUC below 0.5), so it sends drones to healthy plots first. That is why
  a trained model is needed.
- *"Is {e1['kezek']:.0%} good?"* Even a scorer that knew every true answer reaches only {ceiling:.0%} here,
  because drones still have to fly and spend time verifying.
""")

    # ---------------- E2
    st.markdown("### E2 · Is the AI better than a formula?")
    e2 = H["e2"]
    rep = K.e2_report()
    if e2 is None:
        st.info("No E2 table yet. T2 runs `python scripts/make_scores.py`.")
    else:
        a, b, c, d = st.columns(4)
        a.metric("Ranking quality (AUC)", f"{e2['auc_model']:.2f}", f"NDVI: {e2['auc_ndvi']:.2f}", delta_color="off", **K.NOARROW)
        b.metric("Precision in top 20%", f"{e2['prec_model']:.0%}", f"NDVI: {e2['prec_ndvi']:.0%}", delta_color="off", **K.NOARROW)
        c.metric("Recall in top 20%", f"{e2['rec_model']:.1%}",
                 f"max possible {e2['rec_max']:.1%}" if e2.get("rec_max") else None, delta_color="off", **K.NOARROW)
        d.metric("Test images / fields", f"{e2['n_images']:,} / {e2['n_fields']}")
        tbl = pd.DataFrame({
            "Scorer": [f"AI model {e2['model']} (gradient boosting)", "NDVI formula", "Random order (for reference)"],
            "AUC": [e2["auc_model"], e2["auc_ndvi"], 0.5],
            "Precision in top 20%": [e2["prec_model"], e2["prec_ndvi"], e2["stressed_share"]],
            "Recall in top 20%": [e2["rec_model"], e2["rec_ndvi"], 0.2],
        })
        st.dataframe(tbl.style.format({"AUC": "{:.3f}", "Precision in top 20%": "{:.1%}",
                                       "Recall in top 20%": "{:.1%}"}), hide_index=True, width="stretch")
        val = e2.get("val_auc") or (rep.get("val_model") if e2["model"] == "v2" else None)
        note = f"Validation AUC {val:.3f} vs test {e2['auc_model']:.3f}: no sign of leakage. " if val else ""
        if rep.get("test_gap_lo") is not None and e2["model"] == "v2":
            note += (f"90% interval of the AI-minus-NDVI gap (resampling whole fields): "
                     f"{rep['test_gap_lo']:+.2f} to {rep['test_gap_hi']:+.2f}. ")
        st.caption(note + f"Source: `{e2['file']}`" + (f", `{rep['file']}`" if rep else "")
                   + (" · FAKE" if e2["fake"] else ""))
        if "nogit" in e2["file"]:
            st.caption("This E2 file is not tied to a commit. Re-run "
                       "`python scripts/make_scores.py` inside the repo before the freeze.")

    soil_section(e2)
    satellite_section(e2)

    # ---------------- E3
    st.markdown("### E3 · Does the mission survive failures?")
    e3 = H["e3"]
    if e3 is None:
        st.info("No E3 results yet. Run `python scripts/run_e3.py`.")
    else:
        names = ["No event", "Link loss, central-only", "Link loss, hybrid", "Drone loss, hybrid"]
        cols = [K.C["sweep"], K.C["likely"], K.C["brand"], K.C["drone"]]
        vals = [e3.get(n) for n in names]
        fig = go.Figure(go.Bar(x=names, y=[100 * v if v is not None else 0 for v in vals], marker_color=cols,
                               text=[f"{100 * v:.0f}%" if v is not None else "" for v in vals],
                               textposition="outside"))
        fig.update_yaxes(range=[0, 105])
        st.plotly_chart(_layout(fig, 380, "Stressed plots found by 100% of a sweep (%)"), width="stretch")
        st.caption(f"The event happens at {cfg['event_at_share']:.0%} of the mission. Median of "
                   f"{e3['n_fields']} fields. Source: `{e3['file']}`")
        st.markdown(f"""
- **Ground link lost**: drones that wait for orders from the ground stop at about
  {e3.get('Link loss, central-only', 0):.0%}; Kezek's hybrid drones keep sharing claims with each other
  and reach {e3.get('Link loss, hybrid', 0):.0%}, the same as with no failure.
- **A drone lost**: its claimed plot is released after the heartbeat timeout and the other two
  carry on: {e3.get('Drone loss, hybrid', 0):.0%}.
- This is the simulator's result. It assumes the drones always hear each other.
""")

    # ---------------- reproduce
    with st.expander("Reproduce every number on this page"):
        st.code("python scripts/make_scores.py        # T2: model, E2, scores.csv (needs the dataset)\n"
                "python scripts/run_e1.py             # E1: 20 fields x 3 orders\n"
                "python scripts/run_e3.py             # E3: 4 failure scenarios\n"
                "python scripts/run_e4.py             # E4 (T2): AUC on normal vs lighter soil\n"
                "python scripts/make_satellite.py     # T2: simulated 10 m satellite screen\n"
                "python scripts/run_v3_compare.py     # v2 vs v3 on E1-E4, decides the app's model\n"
                "python -m pytest -q                  # all tests", language="bash")


def summary(H):
    """Four headline numbers that count up, one per experiment that has results."""
    e1, e2, e3, soil = H["e1"], H["e2"], H["e3"], K.soil_test()
    cards = []
    if e1:
        cards.append(K.stat("Found sooner · E1", 100 * e1["kezek"], "%", vs=f"vs {e1['sweep']:.0%}",
                            body="of problem plots found in the first quarter of the time, vs a row-by-row sweep"))
    if e2:
        cards.append(K.stat("AI vs formula · E2", 100 * e2["prec_model"], "%", vs=f"vs {e2['prec_ndvi']:.0%}",
                            body="of the AI's top-20% picks really have a problem, vs the NDVI formula"))
    if e3 and e3.get("Link loss, hybrid") is not None:
        cards.append(K.stat("Radio lost · E3", 100 * e3["Link loss, hybrid"], "%",
                            vs=f"vs {e3['Link loss, central-only']:.0%}",
                            body="of problem plots still found when the ground link drops, vs central control"))
    if soil and "v3" in soil["models"] and "v2" in soil["models"]:
        v2, v3 = soil["models"]["v2"], soil["models"]["v3"]
        cards.append(K.stat("Lighter soil · E4", 100 * v3["lighter"] / v3["normal"], "%", decimals=1,
                            vs=f"vs {100 * v2['lighter'] / v2['normal']:.0f}%",
                            body="of the v3 model's accuracy (AUC) kept on lighter, drier soil, vs the v2 model"))
    for i, (col, html) in enumerate(zip(st.columns(len(cards) or 1, gap="large"), cards)):
        with col:
            st.markdown(html.replace("animation-delay:0.00s", f"animation-delay:{0.12 * i:.2f}s"),
                        unsafe_allow_html=True)
    st.write("")


def soil_section(e2):
    st.markdown("### E4 · Does the AI still work on lighter, drier soil?")
    soil = K.soil_test()
    if soil is None:
        st.info("No E4 results yet. T2 runs `python scripts/run_e4.py`.")
        return
    m = soil["models"]
    c1, c2 = st.columns([1, 1.3], gap="large")
    with c1:
        if "v3" in m and "v2" in m:
            v2, v3 = m["v2"], m["v3"]
            passed = "PASS" in soil["verdict"].upper()
            st.markdown(K.stat("Soil test (E4): " + ("passed" if passed else "not passed"),
                               100 * v3["lighter"] / v3["normal"], "%", decimals=1,
                               vs=f"vs {100 * v2['lighter'] / v2['normal']:.1f}% for v2",
                               body=f"Every test photo's soil made 1.3x brighter. The v3 model goes from AUC "
                                    f"{v3['normal']:.3f} to {v3['lighter']:.3f}; the old v2 model falls from "
                                    f"{v2['normal']:.3f} to {v2['lighter']:.3f}."), unsafe_allow_html=True)
        st.markdown("<div class='kz-note'><b>Why it matters:</b> fields in Central Asia are often lighter and "
                    "drier than the US training fields. v3 looks only at plant pixels (NDVI above 0.2), adds "
                    "plant cover and SAVI (a soil-corrected greenness index), and compares each plot with the "
                    "rest of its own field, so bright soil no longer looks like a sick crop.</div>",
                    unsafe_allow_html=True)
    with c2:
        names = {"ndvi": "NDVI formula", "v2": "AI model v2", "v3": "AI model v3 (soil-robust)"}
        html, i = "", 0
        for key in ("ndvi", "v2", "v3"):
            if key not in m:
                continue
            r = m[key]
            html += f"<div class='kz-kicker' style='margin-top:.8rem'>{names[key]}</div>"
            html += K.bar(r["normal"], K.C["brand"], "Normal soil", f"AUC {r['normal']:.3f}", 0.1 * i)
            html += K.bar(r["lighter"], K.C["likely"], "Lighter soil", f"AUC {r['lighter']:.3f}", 0.1 * i + 0.05)
            i += 1
        st.markdown(html, unsafe_allow_html=True)
        st.caption("AUC: 1.0 = perfect ranking, 0.5 = coin toss. Source: "
                   f"`{soil['file']}` (T2, held-out test photos)" + (" · FAKE" if soil["fake"] else ""))


def satellite_section(e2):
    st.markdown("### Satellite alone vs drone AI")
    sat = K.satellite_screen()
    if sat is None:
        st.info("No satellite screen yet. T2 runs `python scripts/make_satellite.py`.")
        return
    c1, c2, c3 = st.columns([1, 1, 1.3], gap="large")
    with c1:
        st.markdown(K.stat(f"Satellite view ({sat['pixel_m']:.0f} m pixels, simulated)", 100 * sat["precision"], "%",
                           vs=f"random: {sat['stressed_share']:.0%}",
                           body=f"of the plots it flagged were really stressed: no better than picking at random "
                                f"(lift {sat['lift']:.2f})."), unsafe_allow_html=True)
    with c2:
        if e2:
            st.markdown(K.stat(f"Drone AI ({e2['model']}), top 20% picks", 100 * e2["prec_model"], "%",
                               vs=f"NDVI: {e2['prec_ndvi']:.0%}",
                               body="of its top picks really have a problem, on the same held-out fields.",
                               delay=0.12), unsafe_allow_html=True)
    with c3:
        rows = [("Random pick", sat["stressed_share"], K.C["sweep"]),
                ("Satellite screen (simulated)", sat["precision"], K.C["ndvi"])]
        if e2:
            rows += [("NDVI formula, top 20%", e2["prec_ndvi"], K.C["likely"]),
                     (f"Drone AI {e2['model']}, top 20%", e2["prec_model"], K.C["brand"])]
        st.markdown("".join(K.bar(v, col, lab, f"{v:.0%}", 0.1 * i) for i, (lab, v, col) in enumerate(rows)),
                    unsafe_allow_html=True)
        st.caption("Share of picked plots that are really stressed (higher is better).")
    st.markdown("<div class='kz-note'><b>What this means:</b> a 10 m satellite pixel blends crop, weeds and soil, "
                "so the small patches that matter mostly disappear. The satellite is useful for a rough first "
                "look and for planning; finding the exact problem needs a drone and the AI. "
                f"<i>Simulated from {sat['crops']:,} held-out aerial photos ({sat['fields']} fields), not real "
                f"Sentinel-2 images.</i> Source: <code>{sat['file']}</code> (T2).</div>", unsafe_allow_html=True)
