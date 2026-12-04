"""Digital twin: a live 3D copy of the field, the drones and the radio links.

Today the twin is fed by the simulator. The same view would be fed by real telemetry
(positions and heartbeats) from drones; the ESP32 heartbeat on the Hardware page is the first
real signal already wired in.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app import common as K
from kezek.scenarios import run_pair

N = K.N
SCEN = {"Normal mission": ("normal", "right"),
        "Ground link lost: Kezek hybrid": ("link_lost", "right"),
        "Ground link lost: central-only": ("link_lost", "left"),
        "Drone 2 lost": ("drone_lost", "right")}
STATION = (-1.6, N + 0.6)   # ground station position (x, y), off the top-left corner


def terrain(x, y):
    """Gentle rolling ground so the field reads as land, not a chart."""
    return 0.35 * np.sin(x / 3.1) + 0.28 * np.cos(y / 2.6) + 0.12 * np.sin((x + y) / 1.7)


def to_xy(cell):
    r, c = cell
    return float(c), float(N - 1 - r)


def surface_values(field, res, t):
    """Colour value per cell: unchecked = AI score shade (0..0.55), healthy 0.78, stress 0.95."""
    status = K.cell_status(field, res, t)
    v = np.zeros((N, N))
    for (r, c), s in status.items():
        y = N - 1 - r
        v[y, c] = 0.95 if s == "stress" else 0.78 if s == "healthy" else 0.55 * field.scores["model"][(r, c)]
    return np.kron(v, np.ones((2, 2)))   # 2 points per cell edge -> crisp plots


COLORSCALE = [[0.0, "#EAEEE3"], [0.30, "#EBD3A0"], [0.55, K.C["likely"]], [0.60, K.C["likely"]],
              [0.70, K.C["healthy"]], [0.86, K.C["healthy"]], [0.87, K.C["stress"]], [1.0, K.C["stress"]]]


def build_figure(field, res, mode: str, t_now: int, t_sweep: int) -> go.Figure:
    xs = np.array([c + d for c in range(N) for d in (-0.47, 0.47)])
    ys = np.array([y + d for y in range(N) for d in (-0.47, 0.47)])
    X, Y = np.meshgrid(xs, ys)
    Z = terrain(X, Y)

    def drone_state(t):
        t = min(t, res.t_end)
        xs_, ys_, zs, cols, texts, tx, ty, tz, sx, sy, sz, mx, my, mz = ([] for _ in range(14))
        link = res.link_up[t]
        alive_pts = []
        for did, cell, alive in res.trace[t]:
            x, y = to_xy(cell)
            tgt = res.targets[t].get(did) if alive else None
            verifying = alive and tgt is not None and tgt == cell
            z = terrain(x, y) + (0.15 if not alive else 1.0 if verifying else 2.4)
            xs_.append(x); ys_.append(y); zs.append(z)
            cols.append(K.C["drone"] if alive else K.C["lost"])
            texts.append(f"D{did}" + ("" if alive else " lost") + (" verifying" if verifying else ""))
            if alive and tgt is not None and tgt != cell:
                gx, gy = to_xy(tgt)
                tx += [x, gx, None]; ty += [y, gy, None]; tz += [z, terrain(gx, gy) + 0.2, None]
            if alive:
                alive_pts.append((x, y, z))
                if link:
                    sx += [STATION[0], x, None]; sy += [STATION[1], y, None]; sz += [1.2, z, None]
        if mode == "hybrid":   # drone-to-drone claim sharing
            for i in range(len(alive_pts)):
                for j in range(i + 1, len(alive_pts)):
                    a, b = alive_pts[i], alive_pts[j]
                    mx += [a[0], b[0], None]; my += [a[1], b[1], None]; mz += [a[2], b[2], None]
        return (xs_, ys_, zs, cols, texts), (tx, ty, tz), (sx, sy, sz), (mx, my, mz), link

    def traces(t):
        (dx, dy, dz, dc, dt), tgt, stl, mesh, link = drone_state(t)
        return [
            go.Surface(x=X, y=Y, z=Z, surfacecolor=surface_values(field, res, t), cmin=0, cmax=1,
                       colorscale=COLORSCALE, showscale=False, hoverinfo="skip",
                       lighting=dict(ambient=0.75, diffuse=0.5, specular=0.05)),
            go.Scatter3d(x=tgt[0], y=tgt[1], z=tgt[2], mode="lines", hoverinfo="skip",
                         line=dict(color=K.C["drone"], width=3, dash="dash"), name="Heading to"),
            go.Scatter3d(x=stl[0], y=stl[1], z=stl[2], mode="lines", hoverinfo="skip",
                         line=dict(color="#6C8FB8", width=2), name="Ground link"),
            go.Scatter3d(x=mesh[0], y=mesh[1], z=mesh[2], mode="lines", hoverinfo="skip",
                         line=dict(color=K.C["brand"], width=4, dash="dot"), name="Drone-to-drone"),
            go.Scatter3d(x=dx, y=dy, z=dz, mode="markers+text", text=dt, textposition="top center",
                         textfont=dict(size=12, color=K.C["ink"]),
                         marker=dict(size=9, color=dc, symbol="diamond", line=dict(color="white", width=1)),
                         hoverinfo="text", name="Drones"),
            go.Scatter3d(x=[STATION[0]], y=[STATION[1]], z=[1.2], mode="markers+text",
                         text=["Ground station" + ("" if link else " (link lost)")],
                         textposition="top center", textfont=dict(size=12, color=K.C["ink"]),
                         marker=dict(size=10, symbol="square", color=K.C["brand"] if link else K.C["alert"]),
                         hoverinfo="text", name="Ground station"),
        ]

    step = max(1, res.t_end // 70)
    ticks = list(range(0, res.t_end, step)) + [res.t_end]
    fig = go.Figure(data=traces(t_now),
                    frames=[go.Frame(data=traces(t), name=str(t)) for t in ticks])
    fig.update_layout(
        height=640, margin=dict(l=0, r=0, t=30, b=0), showlegend=True,
        legend=dict(orientation="h", y=1.04, x=0.0, bgcolor="rgba(0,0,0,0)", font=dict(size=12, color=K.C["muted"])),
        paper_bgcolor=K.C["paper"],
        scene=dict(xaxis=dict(visible=False), yaxis=dict(visible=False), zaxis=dict(visible=False),
                   aspectmode="manual", aspectratio=dict(x=1.25, y=1.25, z=0.3),
                   camera=dict(eye=dict(x=0.75, y=-1.05, z=0.62), center=dict(x=0, y=0, z=-0.12))),
        updatemenus=[dict(type="buttons", direction="left", x=0.0, y=0.02, xanchor="left", yanchor="bottom",
                          showactive=False, bgcolor=K.C["paper"], bordercolor=K.C["ink"], borderwidth=1,
                          font=dict(color=K.C["ink"], size=12), pad=dict(l=4, r=4, t=4, b=4),
                          buttons=[dict(label="Play", method="animate",
                                        args=[None, dict(frame=dict(duration=120, redraw=True),
                                                         fromcurrent=True, transition=dict(duration=0))]),
                                   dict(label="Pause", method="animate",
                                        args=[[None], dict(frame=dict(duration=0, redraw=False),
                                                           mode="immediate")])])],
        sliders=[dict(x=0.16, y=0.02, len=0.82, yanchor="bottom", bgcolor=K.C["panel"], bordercolor=K.C["line"],
                      activebgcolor=K.C["ink"], tickcolor=K.C["line"], font=dict(color=K.C["muted"], size=11),
                      active=min(range(len(ticks)), key=lambda i: abs(ticks[i] - t_now)),
                      currentvalue=dict(prefix="Mission ", suffix="", font=dict(size=13)), pad=dict(t=0, b=0), steps=[dict(method="animate", label=f"{100 * t / t_sweep:.0f}%",
                                                 args=[[str(t)], dict(mode="immediate",
                                                                      frame=dict(duration=0, redraw=True))])
                                            for t in ticks])],
    )
    return fig


@st.cache_resource
def get_run(seed: int, scenario: str):
    return run_pair(K.get_field(seed), scenario, K.get_cfg())


def render():
    K.style()
    seed = st.session_state.get("seed", K.DEMO_SEED)
    field = K.get_field(seed)

    K.header("Digital twin", "A live 3D copy of the field, the drones and their radio links.",
             "Every plot carries its photo, its AI score and what the drones have confirmed. "
             "The twin shows who talks to whom: blue lines are the ground link, dotted green lines are "
             "drones sharing claims with each other. Press Play, or drag the time slider.", field=True)

    c1, c2 = st.columns([1.4, 1])
    with c1:
        choice = st.selectbox("Mission", list(SCEN), key="tw_scen")
    scenario, side = SCEN[choice]
    pair = get_run(seed, scenario)
    res = pair[side]["result"]
    mode = "central" if (scenario == "link_lost" and side == "left") else "hybrid"
    ts = pair["t_sweep"]
    with c2:
        pct = st.slider("Inspect the twin at (% of a full sweep)", 0, int(100 * res.t_end / ts),
                        int(100 * K.get_cfg()["d_cutoff"]), step=1, key="tw_pct")
    t = min(res.t_end, int(pct / 100 * ts))

    K.legend([(K.C["stress"], "Stress confirmed"), (K.C["healthy"], "Checked, healthy"),
              (K.C["likely"], "Not checked, high AI priority"), ("#EAEEE3", "Not checked, low priority"),
              (K.C["drone"], "Drone"), (K.C["brand"], "Ground station")])

    left, right = st.columns([1.75, 1], gap="large")
    with left:
        st.plotly_chart(build_figure(field, res, mode, t, ts), width="stretch",
                        config={"displaylogo": False, "modeBarButtonsToRemove": ["toImage"]})
    with right:
        status = K.cell_status(field, res, t)
        found = sum(1 for s in status.values() if s == "stress")
        checked = sum(1 for s in status.values() if s != "open")
        a, b, c = st.columns(3)
        a.metric("Plots checked (of 144)", f"{checked}")
        b.metric("Stress found", f"{found}/{res.total_stressed}")
        c.metric("Ground link", "up" if res.link_up[t] else "LOST")

        st.markdown("**Drones right now**")
        rows = []
        for did, cell, alive in res.trace[t]:
            tgt = res.targets[t].get(did)
            done = sum(1 for (tk, _, d, _) in res.verify_log if d == did and tk <= t)
            holding = tgt is None and mode == "central" and not res.link_up[t]
            state = ("lost" if not alive else "holding: no orders" if holding
                     else "choosing next plot" if tgt is None
                     else "verifying" if tgt == cell else "flying")
            rows.append({"Drone": f"D{did}", "At": K.cell_name(cell), "State": state,
                         "Heading to": K.cell_name(tgt) if (alive and tgt) else "-", "Done": done})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

        link = K.get_link()
        if link is not None:
            snap = link.snapshot()
            hid = int(K.hw_cfg().get("hardware_drone_id", 2))
            d = snap["drones"].get(hid)
            st.caption(f"Real hardware: drone board {hid} "
                       + (f"alive, last heartbeat {d['age_s']:.1f} s ago" if d and d["alive"] else "silent")
                       + f"; ground link {'up' if snap['link_up'] else 'cut'}.")

        st.markdown("**Inspect a plot**")
        rank = K.priority_rank(field)
        cells = sorted(field.image_ids, key=lambda cl: rank[cl])
        pick = st.selectbox("Plot (sorted by AI priority)", cells, format_func=lambda cl:
                            f"{K.cell_name(cl)} · priority #{rank[cl]} · {status[cl]}", key="tw_cell")
        log = {cl: (tk, d) for (tk, cl, d, _) in res.verify_log}
        i1, i2 = st.columns([1, 1.6])
        i1.image(K.thumb_image(field.image_ids[pick], 160), width=150)
        lines = [f"**Plot {K.cell_name(pick)}**",
                 f"AI score {field.scores['model'][pick]:.2f} (priority #{rank[pick]} of 144)",
                 f"NDVI score {field.scores['ndvi'][pick]:.2f}"]
        if pick in log and log[pick][0] <= t:
            tk, d = log[pick]
            kind = K.stress_type(field.image_ids[pick]) if field.stressed[pick] else None
            lines.append(f"Checked by D{d} at {100 * tk / ts:.0f}%: "
                         + ("**stress confirmed**" + (f" ({kind.replace('_', ' ')})" if kind else "")
                            if field.stressed[pick] else "healthy"))
        else:
            lines.append("Not checked yet. The true answer stays hidden until a drone verifies it.")
        i2.markdown("  \n".join(lines))

    with st.expander("What a digital twin is, and what feeds this one"):
        st.markdown("""
A **digital twin** is a live software copy of a real system. Here it is a copy of one field
(144 plots), three drones, a ground station and the radio links between them.

| Layer | Today (hackathon) | In a real deployment |
|---|---|---|
| Plot photos | Held-out Agriculture-Vision images | Photos from a first, fast survey flight |
| AI score per plot | T2's model, from `outputs/scores.csv` | Same model, retrained on local images |
| Drone positions | The simulator (`kezek/sim.py`) | GPS telemetry from each drone (MAVLink) |
| Heartbeats, link state | Simulator, **plus a real ESP32 heartbeat** (Hardware page) | Mesh radio on every drone |
| Verified answers | Ground-truth masks from the dataset | Close-up photos and the agronomist's notes |

The twin uses the same `MissionResult` the Mission control page animates, so the two views
always agree.
""")
