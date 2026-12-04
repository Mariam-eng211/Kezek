"""The AI model: what it is, how it was trained, how good it is, how fast it is."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app import common as K

FEATURES = [
    ("r_mean, g_mean, b_mean", "Average red, green and blue brightness of the plot"),
    ("nir_mean", "Average near-infrared brightness (healthy leaves reflect a lot of it)"),
    ("r_std, g_std, b_std, nir_std", "How uneven each colour is across the plot (patchiness)"),
    ("ndvi_mean, ndvi_std", "Average and spread of NDVI = (NIR - red) / (NIR + red), the classic greenness index"),
    ("ndvi_p10, ndvi_p50, ndvi_p90", "NDVI of the driest 10%, the middle, and the greenest 10% of pixels"),
    ("ndvi_low_share", "Share of pixels with NDVI below 0.3 (bare or struggling)"),
    ("green_texture", "Edge strength in the green channel: rows, gaps and weed clumps"),
]


def roc(y, s):
    order = np.argsort(-s, kind="stable")
    y = np.asarray(y)[order]
    tp, fp = np.cumsum(y), np.cumsum(1 - y)
    return np.r_[0, fp / max(fp[-1], 1)], np.r_[0, tp / max(tp[-1], 1)]


def render():
    K.style()
    df, fake = K.get_scores()
    rep = K.e2_report()
    H = K.headline_numbers()
    K.header("The AI model", "A small, fast model that ranks plots by how likely they are stressed.",
             "The model looks at one aerial photo of one plot and outputs a number from 0 to 1. "
             "It does not fly anything and it does not diagnose. It only decides the order in which "
             "drones check plots.")

    st.graphviz_chart("""
digraph {
  rankdir=LR; bgcolor="transparent"; node [shape=box, style="rounded", color="#13261F", penwidth=1.2,
  fontname="Helvetica", fontsize=11, fontcolor="#13261F", margin="0.18,0.1"]; edge [color="#56655C"];
  photo [label="Aerial photo of a plot\\n(red, green, blue,\\nnear-infrared)"];
  feats [label="15 numbers per photo\\n(colour, NDVI, texture)"];
  model [label="Gradient-boosting model\\n(HistGradientBoosting)", style="rounded,filled", fillcolor="#13261F", fontcolor="#F1F3EC"];
  score [label="Score 0-1\\n= check-first priority"];
  plan  [label="Planner:\\nscore / (1 + distance)"];
  drone [label="Drones verify\\nhighest first"];
  photo -> feats -> model -> score -> plan -> drone;
}""")

    st.markdown("### How it was trained")
    c1, c2 = st.columns([1.1, 1], gap="large")
    with c1:
        st.markdown(f"""
1. **Data:** Agriculture-Vision (CVPR 2020), aerial photos of US farmland taken from aircraft,
   with near-infrared. 512 x 512 px crops, 10-20 cm per pixel.
2. **Label:** a plot is *stressed* if drying out, nutrient deficiency, a weed cluster or standing
   water covers at least 5% of it (from the dataset's hand-drawn masks).
3. **Split by field, never by image:** photos from one farm field never appear in two sets, so the
   model cannot "recognise the farm". Train / validation / test come from different fields.
4. **Every choice made on validation only:** the NDVI direction, the model settings
   ({rep.get('params', 'small grid search')}). The test fields were scored **once**, at the end.
5. **Kill rule set in advance:** if the model did not beat NDVI by more than its own seed-to-seed
   spread, we would drop the AI claim. Result: **{'passed' if rep.get('kill_passed') else 'see report'}**
   (seed spread {rep.get('spread', float('nan')):.3f}). Leakage alarms: {rep.get('alarms', '?')}.
""")
    with c2:
        if rep.get("splits"):
            st.dataframe(pd.DataFrame(rep["splits"], columns=["Set", "Images", "Fields", "Stressed %"]),
                         hide_index=True, width="stretch")
        st.dataframe(pd.DataFrame(FEATURES, columns=["Feature", "What it measures"]),
                     hide_index=True, width="stretch", height=300)

    st.markdown("### How well it ranks, on held-out test fields")
    test = df[df["split"] == "test"]
    y = test["label"].to_numpy()
    c1, c2 = st.columns(2, gap="large")
    with c1:
        fig = go.Figure()
        for col, name, colour in (("score_model", "AI model", K.C["stress"]), ("score_ndvi", "NDVI", K.C["ndvi"])):
            fx, fy = roc(y, test[col].to_numpy())
            fig.add_trace(go.Scatter(x=fx, y=fy, name=name, line=dict(color=colour, width=3)))
        fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], name="Coin flip", line=dict(color="#AAA", dash="dot")))
        fig.update_layout(height=360, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", title="ROC curve (computed live from scores.csv)",
                          legend=dict(orientation="h", y=-0.2))
        fig.update_xaxes(title="Healthy plots flagged (false alarms)", gridcolor="#EEE")
        fig.update_yaxes(title="Stressed plots caught", gridcolor="#EEE")
        st.plotly_chart(fig, width="stretch")
    with c2:
        fig = go.Figure()
        for lab, name, colour in ((1, "Stressed plots", K.C["stress"]), (0, "Healthy plots", K.C["healthy"])):
            fig.add_trace(go.Histogram(x=test.loc[test["label"] == lab, "score_model"], name=name,
                                       marker_color=colour, opacity=0.7, nbinsx=25))
        fig.update_layout(barmode="overlay", height=360, margin=dict(l=10, r=10, t=30, b=10),
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", title="AI scores on test plots",
                          legend=dict(orientation="h", y=-0.2))
        fig.update_xaxes(title="AI score (rank-scaled, 1 = check first)", gridcolor="#EEE")
        fig.update_yaxes(title="Plots", gridcolor="#EEE")
        st.plotly_chart(fig, width="stretch")
    e2 = H["e2"]
    if e2:
        st.caption(f"Test AUC: model {e2['auc_model']:.3f}, NDVI {e2['auc_ndvi']:.3f}. "
                   f"Of the plots the model ranks in its top 20%, {e2['prec_model']:.0%} are truly stressed "
                   f"(random order would give {e2['stressed_share']:.0%}). " + ("FAKE data." if fake else ""))

    st.markdown("### Speed and size")
    timing = K.model_timing()
    if timing:
        st.success(f"Measured by `scripts/time_model.py`: {timing}")
    else:
        st.info("Not measured on this laptop yet. T2 runs `python scripts/time_model.py --data data/av2017`, "
                "which writes `outputs/timing.txt` (milliseconds per plot and the model file size). "
                "Say the measured number on stage, never a guess.")

    st.markdown("### Why this model and not a big neural network")
    a, b, c = st.columns(3)
    with a:
        K.card("Runs on any laptop", "No GPU and no internet. Training takes about 30 seconds once the "
               "features are extracted. Scoring a plot is a few milliseconds.")
    with b:
        K.card("Explainable inputs", "Every input is a number an agronomist recognises: colour, "
               "near-infrared, NDVI, texture. No black-box pixels.")
    with c:
        K.card("Honest limits", "Trained on US farms. Before selling anything we retrain on local Kyrgyz "
               "images from a pilot; the dataset licence forbids commercial use anyway.")
    with st.expander("Scores are a ranking, not a probability"):
        st.markdown("T2 rank-scales scores to 0-1 over all validation and test photos: 1.00 means "
                    "*the most suspicious photo in the set*, not '100% sure'. Ranking is all the "
                    "planner needs. Both the AI and NDVI scores are scaled the same way, so the "
                    "comparison is fair.")
