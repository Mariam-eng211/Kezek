"""Tech stack: how the parts fit, from the morning visit list to the proof flight.

An animated diagram (inline SVG, CSS only), the layers with what is built and what is roadmap,
how one photo becomes a decision, the radio messages, and a code map counted from the repo.
"""
from __future__ import annotations

import base64
import re

import pandas as pd
import streamlit as st

from app import common as K

ROOT = K.ROOT

# The diagram is drawn as an SVG image (Streamlit strips inline <svg>); its CSS lives inside the SVG,
# so the animation runs in the image itself and stops for people who ask for reduced motion.
DIAGRAM_CSS = """<style>
.kz-arch text { font-family: 'Golos Text', 'Segoe UI', Helvetica, Arial, sans-serif; fill: #13261F; }
.kz-arch .sub { fill: #56655C; font-size: 12.5px; }
.kz-arch .lane { font-size: 13px; fill: #56655C; letter-spacing: .02em; }
.kz-arch .hi text { fill: #FFFFFF; } .kz-arch .hi .sub { fill: #DCEBE1; }
.kz-arch .flow { fill: none; stroke: #2E63B0; stroke-width: 2; stroke-dasharray: 7 7; }
.kz-arch .back { fill: none; stroke: #EE6A2E; stroke-width: 2; stroke-dasharray: 7 7; }
.kz-arch .nd { opacity: 1; }
@keyframes kz-dash { to { stroke-dashoffset: -28; } }
@keyframes kz-in { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: no-preference) {
  .kz-arch .flow, .kz-arch .back { animation: kz-dash 1.1s linear infinite; }
  .kz-arch .nd { animation: kz-in .7s cubic-bezier(.2,.7,.2,1) both; transform-box: fill-box; }
}
</style>"""


def _box(x, y, w, h, lines, delay, hi=False):
    fill, stroke = ("#2B6A4C", "#2B6A4C") if hi else ("#FBFCF8", "#C3CCBC")
    out = (f"<g class='nd{' hi' if hi else ''}' style='animation-delay:{delay:.2f}s'>"
           f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='10' fill='{fill}' stroke='{stroke}'/>")
    ty = y + 24
    for i, t in enumerate(lines):
        cls = "" if i == 0 else " class='sub'"
        size = "font-size='15' font-weight='500'" if i == 0 else ""
        out += f"<text x='{x + 14}' y='{ty}' {size}{cls}>{t}</text>"
        ty += 20 if i == 0 else 17
    return out + "</g>"


def _arrow(path, cls="flow"):
    return f"<path class='{cls}' d='{path}' marker-end='url(#kz-ah{'' if cls == 'flow' else '2'})'/>"


def diagram(hw: dict) -> str:
    hb, to = hw.get("heartbeat_ms", 200), hw.get("heartbeat_timeout_s", 1.5)
    s = ("<svg xmlns='http://www.w3.org/2000/svg' class='kz-arch' viewBox='0 0 1120 500' width='1120' height='500'>"
         + DIAGRAM_CSS + "<defs>"
         "<marker id='kz-ah' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto'>"
         "<path d='M0,0 L10,5 L0,10 z' fill='#2E63B0'/></marker>"
         "<marker id='kz-ah2' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto'>"
         "<path d='M0,0 L10,5 L0,10 z' fill='#EE6A2E'/></marker></defs>")
    for y, h, label in ((6, 132, "1 · PRIORITIZE  (office, every morning)"),
                        (160, 178, "2 · CHECK  (on each drone, no internet needed)"),
                        (360, 134, "3 · FIX AND PROVE  (ground station, phones, dashboard)")):
        s += (f"<rect x='0' y='{y}' width='1120' height='{h}' rx='14' fill='#E1E7DA' opacity='.45'/>"
              f"<text class='lane' x='1104' y='{y + 22}' text-anchor='end'>{label}</text>")
    # lane 1
    ins = [("Buyer's farm list", "contracts, hectares"), ("Past problem farms", "last season's history"),
           ("Farmer calls", "reported problems"), ("Satellite, rough look", "Sentinel-2, free, 10 m")]
    for i, (a, b) in enumerate(ins):
        s += _box(16 + i * 196, 40, 176, 66, [a, b], 0.05 * i)
        if i < 3:
            s += f"<text x='{16 + i * 196 + 182}' y='79' font-size='18' fill='#56655C'>+</text>"
    s += _arrow("M800,73 L846,73")
    s += _box(850, 34, 254, 80, ["Today's visit list", "priority = risk ÷ (1 + distance)",
                                 "riskiest and closest first"], 0.25, hi=True)
    # lane 1 -> lane 2
    s += _arrow("M976,114 C976,150 120,140 120,196")
    # lane 2
    chain = [("RGB + near-infrared", "camera, one photo", "per plot"),
             ("38 features", "NDVI, SAVI, plant cover,", "vs the rest of the field"),
             ("AI model", "gradient boosting", "score 0 to 1"),
             ("Planner", "best score ÷ (1 + distance)", "claims the plot"),
             ("Flight controller", "ArduPilot or PX4", "flies to the plot")]
    for i, (a, b, c) in enumerate(chain):
        x = 16 + i * 222
        s += _box(x, 198, 196, 84, [a, b, c], 0.35 + 0.07 * i, hi=(i == 2))
        if i < 4:
            s += _arrow(f"M{x + 198},240 L{x + 220},240")
    s += _box(16, 292, 640, 38, [f"Mesh radio: CLAIM · VERIFIED · HEARTBEAT every {hb} ms; silent {to} s = lost"],
              0.75)
    # lane 2 -> lane 3
    s += _arrow("M120,330 L120,396")
    # lane 3
    out = [("Ground station", "laptop or tablet", "gets VERIFIED plots"),
           ("Farmer alert", "free, Russian or English", "where, what, what to do"),
           ("Proof flight", "about a week later", "fixed, again, or sprayer"),
           ("Buyer dashboard", "found, fixed, proven", "per farm and season")]
    for i, (a, b, c) in enumerate(out):
        x = 16 + i * 278
        s += _box(x, 396, 250, 84, [a, b, c], 0.85 + 0.07 * i, hi=(i == 3))
        if i < 3:
            s += _arrow(f"M{x + 252},438 L{x + 276},438")
    # proof flight loops back to the drone
    s += _arrow("M697,396 C697,345 780,335 780,286", cls="back")
    s += "<text class='sub' x='796' y='352'>second flight, same plot</text>"
    svg = (s + "</svg>").replace("\n", " ")
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (f"<img src='data:image/svg+xml;base64,{b64}' style='width:100%;height:auto;display:block' "
            f"alt='Kezek architecture: prioritize in the office, check on each drone, fix and prove on the ground'>")


def code_map() -> pd.DataFrame:
    rows = [("kezek/features.py", "Turns one photo into numbers (NDVI, SAVI, plant cover, texture)", "T2"),
            ("kezek/model.py", "Trains and checks the gradient boosting model, field-relative features", "T2"),
            ("kezek/sim.py", "The drone simulator: one field, several drones, radio loss, drone loss", "T1"),
            ("kezek/planners.py", "Who flies where: score ÷ (1 + distance), claims, proof flights, visit list", "T1"),
            ("kezek/visits.py", "The agronomist's season across a buyer's farms", "T1"),
            ("kezek/hardware.py", "Reads the ESP32 heartbeat over USB (or a virtual pair)", "T1"),
            ("scripts/", "Make scores, run E1 to E4, the satellite screen, v2 vs v3", "T1 and T2"),
            ("app/", "This app: Streamlit pages, charts, 3D views", "T3"),
            ("firmware/", "ESP32 code for the drone and ground boards (Arduino)", "T1"),
            ("config.yaml", "Every assumption, each tagged cited or assumption", "All")]
    out = []
    for path, what, owner in rows:
        p = ROOT / path
        files = [p] if p.is_file() else [f for f in p.rglob("*") if f.suffix in (".py", ".ino", ".yaml", ".cpp", ".h")
                                         and "__pycache__" not in f.parts] if p.exists() else []
        lines = sum(len(f.read_text(encoding="utf-8", errors="ignore").splitlines()) for f in files)
        out.append({"Where": path, "What it does": what, "Lines": f"{lines:,}" if lines else "", "Owner": owner})
    return pd.DataFrame(out).set_index("Where")


def test_count() -> tuple[int, int]:
    files = sorted((ROOT / "tests").glob("test_*.py"))
    n = sum(len(re.findall(r"^def test_", f.read_text(encoding="utf-8"), flags=re.M)) for f in files)
    return n, len(files)


def render():
    K.style()
    K.header("Tech stack", "How the parts fit, from the morning visit list to the proof flight.",
             "Kezek is three loops: the office ranks today's farms, each drone decides on board which plot to "
             "check next, and the ground side alerts the farmer and proves the fix. The blue dashes show data "
             "moving; the orange loop is the proof flight a week later.")
    st.markdown(diagram(K.hw_cfg()), unsafe_allow_html=True)

    st.markdown("### Layer by layer")
    S = "<span class='kz-yes'>Built and tested</span>"
    SIM = "<span class='kz-part'>Built, in simulation</span>"
    D = "<span class='kz-part'>Designed</span>"
    R = "<span class='kz-no'>Roadmap</span>"
    layers = [
        ("AI model", "Scores each photo 0 to 1: how likely a problem (dry patch, weeds, nutrients, water)",
         "Python, scikit-learn HistGradientBoosting, 38 soil-robust features (v3)", S),
        ("Evidence pipeline", "E1 to E4 on held-out fields, file names carry the code version",
         "Python scripts, pandas, numpy; 20 seeds per experiment", S),
        ("Drone planner", "Each drone takes the best score ÷ (1 + distance) and claims it; keeps going if the "
         "ground link drops", "Python (kezek/planners.py, kezek/sim.py)", SIM),
        ("Visit planning", "Ranks the buyer's farms every morning; proof flights after a week",
         "Python (kezek/visits.py)", SIM),
        ("Radio heartbeat", "A real drone-to-ground heartbeat; unplug the board and the drone is lost",
         "Two ESP32 boards, ESP-NOW, USB serial at 115,200 baud", S),
        ("App and dashboards", "Mission control, buyer and farmer dashboards, evidence, 3D views",
         "Streamlit, Plotly, three.js; runs on a laptop with no internet", S),
        ("Kezek drone", "Airframe, flight controller, companion computer, RGB + NIR camera, mesh radio",
         "Pixhawk-class (ArduPilot or PX4), Raspberry Pi 5 class; 3D model and parts list", D),
        ("Farmer alerts", "SMS or messenger alert in Russian or English, printable report",
         "Texts and report built; sending SMS is next", R),
        ("Satellite input", "A rough first look for the visit list (never proof)",
         "Sentinel-2 (free); simulated from aerial photos so far", R),
    ]
    head = "".join(f"<th>{c}</th>" for c in ("Layer", "What it does", "Built with", "Status"))
    body = "".join(f"<tr><td><b style='font-weight:500'>{a}</b></td><td>{b}</td><td>{c}</td><td>{d}</td></tr>"
                   for a, b, c, d in layers)
    st.markdown(f"<div class='kz-card' style='overflow-x:auto'><table class='kz-matrix'><tr>{head}</tr>{body}"
                f"</table></div>", unsafe_allow_html=True)

    st.markdown("### How one photo becomes a decision")
    steps = [("01", "Photo", "One 512 px crop of a plot: red, green, blue and near-infrared light."),
             ("02", "Features", "38 numbers: greenness (NDVI), soil-corrected greenness (SAVI), plant cover, "
                                "texture, each also compared with the rest of the same field."),
             ("03", "Model", "Gradient boosting: hundreds of small yes/no questions added together. Small and "
                             "fast enough for a drone computer."),
             ("04", "Score", "A number from 0 to 1: how likely this plot has a problem. The AI never diagnoses; "
                             "it only decides the order."),
             ("05", "Priority", "Score ÷ (1 + distance). The drone flies to the highest and tells the others "
                                "it has claimed it.")]
    for col, (n, t, text) in zip(st.columns(5, gap="medium"), steps):
        with col:
            st.markdown(f"<div class='kz-card'><div class='kz-step'>{n}</div><h4>{t}</h4><p>{text}</p></div>",
                        unsafe_allow_html=True)
    st.markdown("<div class='kz-note'><b>Worked example.</b> Plot A scores 0.90 but is 3 plots away: "
                "0.90 ÷ (1 + 3) = 0.225. Plot B scores 0.60 and is next door: 0.60 ÷ (1 + 1) = 0.30. The drone "
                "checks B first, then A, so it spends its battery on checking, not on flying back and forth."
                "</div>", unsafe_allow_html=True)
    timing = K.model_timing()
    if timing:
        st.caption(f"Measured speed of the model (T2, scripts/time_model.py): {timing}")

    st.markdown("### Radio messages between drones")
    hw = K.hw_cfg()
    st.table(pd.DataFrame([
        {"Message": "CLAIM", "Sent when": "A drone picks its next plot", "Why": "No two drones fly to the same plot"},
        {"Message": "VERIFIED", "Sent when": "A drone has photographed and scored a plot",
         "Why": "Everyone crosses it off; the ground station logs it for the alert"},
        {"Message": "HEARTBEAT", "Sent when": f"Every {hw.get('heartbeat_ms', 200)} ms",
         "Why": f"Silent for {hw.get('heartbeat_timeout_s', 1.5)} s = drone lost; its claimed plot and queue "
                f"are shared out"},
    ]).set_index("Message"))
    st.caption("Values from config.yaml, section hardware. The ESP32 boards on the Hardware link page send the "
               "real heartbeat.")

    st.markdown("### Code map")
    st.table(code_map())
    n, files = test_count()
    st.caption(f"{n} test functions in {files} files (pytest; some run for several cases). Counted from the "
               f"repository when this page loads.")

    st.markdown("### Why these choices")
    a, b, c = st.columns(3, gap="large")
    with a:
        K.card("Gradient boosting, not a big neural network", "Works well with a few thousand labelled photos, "
               "runs in milliseconds on a small computer, and we can see which features matter.")
    with b:
        K.card("One simulator for every number", "E1 to E3, Mission control and the buyer dashboard all call "
               "the same Python code with fixed seeds, so anyone can re-run them and get the same result.")
    with c:
        K.card("Works offline", "Fields have poor signal. The drones decide on board, and this app runs on a "
               "laptop with Wi-Fi off.")
