"""Farmer dashboard: what the cooperative's agronomist sees after a flight.

In a real deployment this page is opened on a phone or laptop after the operator's flight
(same app, hosted by the operator), or printed with the download button.
"""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from app import common as K
from kezek.scenarios import run_pair


@st.cache_resource
def kezek_run(seed: int):
    return run_pair(K.get_field(seed), "normal", K.get_cfg())["right"]["result"]


def plot_table(field, res, t, L, tpl) -> pd.DataFrame:
    rank = K.priority_rank(field)
    status = K.cell_status(field, res, t)
    rows = []
    for cell, image_id in field.image_ids.items():
        s = status[cell]
        kind = (K.stress_type(image_id) or "unknown") if s == "stress" else None
        if s == "stress":
            action = tpl["actions"][kind][L]
        elif s == "open" and rank[cell] <= 30:
            action = tpl["actions"]["likely"][L]
        else:
            action = tpl["actions"]["healthy" if s == "healthy" else "open"][L]
        rows.append({"cell": cell, "image_id": image_id, "plot": K.cell_name(cell), "rank": rank[cell],
                     "score": field.scores["model"][cell], "status": s,
                     "problem": tpl["problems"][kind][L] if kind else "", "action": action})
    df = pd.DataFrame(rows)
    # Confirmed problems first, then likely ones by AI priority, healthy plots last.
    order = {"stress": 0, "open": 1, "healthy": 2}
    return df.assign(_o=df["status"].map(order)).sort_values(["_o", "rank"]).drop(columns="_o")


def printable(df, field_no, pct, L, tpl) -> str:
    T = lambda k: tpl[k][L] if isinstance(tpl[k], dict) and L in tpl[k] else tpl[k]  # noqa: E731
    rows = "".join(
        f"<tr><td>{r.plot}</td><td>{r.rank}</td><td>{html.escape(tpl['status'][r.status][L])}</td>"
        f"<td>{html.escape(r.problem)}</td><td>{html.escape(r.action)}</td></tr>"
        for r in df.itertuples() if r.status != "healthy")
    lab = tpl["labels"]
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Kezek {T('title')}</title>
<style>body{{font-family:Arial,sans-serif;margin:32px;color:#1E2B22}}table{{border-collapse:collapse;width:100%}}
td,th{{border:1px solid #ccc;padding:6px 8px;text-align:left;font-size:13px}}th{{background:#ECE8DD}}</style></head>
<body><h1>Kezek · {T('title')} #{field_no}</h1><p>{T('subtitle')} · {K.now_str()} · {pct}%</p>
<table><tr><th>{lab['cell'][L]}</th><th>{lab['priority'][L]} ({lab['rank'][L]})</th><th>{lab['status'][L]}</th>
<th>{lab['problem'][L]}</th><th>{lab['action'][L]}</th></tr>{rows}</table>
<p><b>{T('footer')}</b></p></body></html>"""


def render():
    K.style()
    tpl = K.get_templates()
    L = K.lang()
    T = lambda key: tpl[key][L]  # noqa: E731
    seed = st.session_state.get("seed", K.DEMO_SEED)
    field = K.get_field(seed)
    res = kezek_run(seed)
    ts = K.get_t_sweep(seed)

    K.eyebrow("Cooperative view")
    st.markdown(f"## {T('title')} #{seed} · {T('subtitle')}")
    K.lede("This is the screen the cooperative's agronomist opens after a flight: a map of the field, "
           "the plots to visit today, and what each drone confirmed. Language: switch in the sidebar."
           if L == "en" else
           "Этот экран агроном кооператива открывает после полёта: карта поля, участки на сегодня "
           "и что подтвердил каждый дрон. Язык переключается слева.")

    pct = st.select_slider(T("flight_time"), options=sorted({10, 25, 50, 75, 100, round(100 * res.t_end / ts)}),
                           value=25, key="farm_pct",
                           help="How long the drones flew before this report. 25% is a short morning "
                                "flight; at the last value every plot has been checked.")
    t = min(res.t_end, round(pct / 100 * ts))
    df = plot_table(field, res, t, L, tpl)

    confirmed = int((df["status"] == "stress").sum())
    checked = int((df["status"] != "open").sum())
    likely = int(((df["status"] == "open") & (df["rank"] <= 30)).sum())
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(tpl["kpi"]["plots"][L], "144")
    k2.metric(tpl["kpi"]["checked"][L], f"{checked}  ({100 * checked / 144:.0f}%)")
    k3.metric(tpl["kpi"]["confirmed"][L], f"{confirmed}")
    k4.metric(tpl["kpi"]["likely"][L], f"{likely}")

    left, right = st.columns([1.05, 1], gap="large")
    with left:
        st.image(K.farm_map(seed, res, t), width="stretch")
        K.legend([(K.C["stress"], tpl["legend"]["stress"][L]), (K.C["likely"], tpl["legend"]["likely"][L]),
                  (K.C["healthy"], tpl["legend"]["healthy"][L]), ("#E4E1D8", tpl["legend"]["open"][L])])
        kinds = df[df["status"] == "stress"]["problem"].value_counts()
        if len(kinds):
            st.markdown(f"**{T('types_title')}**")
            st.bar_chart(kinds.rename_axis(None), color=K.C["stress"], horizontal=True, height=180)
    with right:
        st.markdown(f"### {T('todo_title')}")
        st.caption(T("todo_help"))
        n_show = st.radio("Show", [5, 10, 20], horizontal=True, key="farm_n", label_visibility="collapsed",
                          format_func=lambda n: f"Top {n}" if L == "en" else f"Первые {n}")
        lab = tpl["labels"]
        for r in df[df["status"] != "healthy"].head(n_show).itertuples():
            c1, c2 = st.columns([1, 3.2])
            c1.image(K.thumb_image(r.image_id, 128), width=96)
            colour = K.C["stress"] if r.status == "stress" else K.C["likely"]
            problem = f" · {r.problem}" if r.problem else ""
            c2.markdown(
                f"<div style='border-left:5px solid {colour};padding-left:.7rem'>"
                f"<b>{lab['cell'][L]} {r.plot}</b> · {lab['priority'][L]} #{r.rank} · "
                f"{tpl['status'][r.status][L]}{problem}<br>"
                f"<span style='color:{K.C['muted']}'>{r.action}</span></div>",
                unsafe_allow_html=True)
        st.markdown(f"<div class='kz-note'>{T('footer')}</div>", unsafe_allow_html=True)
        out = df.drop(columns=["cell"]).rename(columns={"image_id": "photo_id"})
        d1, d2 = st.columns(2)
        d1.download_button(T("download_csv"), out.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"kezek_field{seed}_{pct}pct.csv", mime="text/csv",
                           width="stretch", icon=":material/table_view:")
        d2.download_button(T("download_html"), printable(df, seed, pct, L, tpl).encode("utf-8"),
                           file_name=f"kezek_field{seed}_report.html", mime="text/html",
                           width="stretch", icon=":material/print:")

    with st.expander("Where farmers see this in real life" if L == "en" else "Где фермер видит это в жизни"):
        st.markdown("""
- **After each flight**, the operator's laptop runs Kezek and publishes this page on the operator's
  own server (or simply on the local Wi-Fi). The agronomist opens a link on a phone; no app install.
- **Offline option:** the operator prints the report (button above) or sends the HTML/CSV file
  by messenger.
- **Problem types** (drying out, weeds, nutrients, standing water) are shown only for plots a
  drone has checked. In this demo, what the drone "sees" comes from the dataset's labelled masks.
  In a real deployment it is the close-up photo plus the agronomist's own visit.
- **The AI never diagnoses.** It only decides the order of visits. The agronomist decides on site.
""")
