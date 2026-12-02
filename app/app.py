"""Kezek demo app.   Run from the repo root:  streamlit run app/app.py

UI design: T3. Simulation: T1 (kezek package). Scores and thumbnails: T2 (outputs/).
Texts: Biz (app/templates.yaml). Assumptions: config.yaml.

Rule from the plan: every number on screen comes from a file or from the simulator.
Nothing is typed in by hand. The app never trains anything and works with Wi-Fi off.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
import yaml  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from kezek.config import load_config  # noqa: E402
from kezek.fields import build_field, fake_scores, load_scores  # noqa: E402
from kezek.scenarios import run_pair  # noqa: E402
from kezek.sim import sweep_time  # noqa: E402

OUT = ROOT / "outputs"
THUMBS = OUT / "thumbs"
N = 12
TILE = 48  # px per cell in the mosaic (12 x 48 = 576 px per panel)
PANEL_PX = 470  # on-screen size: both panels and counters fit on a 1920 x 1080 projector

SCENARIOS = {"Normal": "normal", "Ground link lost": "link_lost", "Drone 2 lost": "drone_lost"}
PANEL_TITLES = {
    "Row sweep": "Baseline: row-by-row sweep",
    "Kezek": "Kezek: AI priority order",
    "Central-only": "Central-only (link lost)",
    "Hybrid": "Kezek hybrid (link lost)",
}

st.set_page_config(page_title="Kezek", layout="wide")


# ------------------------------------------------------------------ data
@st.cache_resource
def get_cfg() -> dict:
    return load_config()


@st.cache_resource
def get_raw_config() -> dict:
    return yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))


@st.cache_resource
def get_scores():
    """(dataframe, is_fake). Real file if it exists, otherwise clearly labelled fake scores."""
    path = OUT / "scores.csv"
    if path.exists():
        df = load_scores(path)
        return df, bool(df["image_id"].astype(str).str.startswith("FAKE").any())
    return fake_scores(), True


@st.cache_resource
def get_templates() -> dict:
    return yaml.safe_load((ROOT / "app" / "templates.yaml").read_text(encoding="utf-8"))


@st.cache_resource
def get_field(seed: int):
    """Same field as E1 for the same seed (T1's build_field)."""
    df, _ = get_scores()
    return build_field(df, seed, N)


def thumb(image_id: str, size: int = TILE) -> np.ndarray:
    """Thumbnail from T2's outputs/thumbs/, or a neutral grey tile if it is missing.

    The placeholder is never coloured by the true label: that would show the answer.
    """
    path = THUMBS / f"{image_id}.png"
    if path.exists():
        img = Image.open(path).convert("RGB").resize((size, size))
        return np.asarray(img, dtype=np.float32) / 255.0
    return np.full((size, size, 3), 0.80, dtype=np.float32)


@st.cache_resource
def get_mosaic(seed: int) -> tuple[np.ndarray, int]:
    """12 x 12 mosaic of thumbnails, and how many real thumbnails were found."""
    field = get_field(seed)
    mosaic = np.zeros((N * TILE, N * TILE, 3), dtype=np.float32)
    found = 0
    for (r, c), image_id in field.image_ids.items():
        found += (THUMBS / f"{image_id}.png").exists()
        mosaic[r * TILE:(r + 1) * TILE, c * TILE:(c + 1) * TILE] = thumb(image_id)
    return mosaic, found


def score_grid(field) -> np.ndarray:
    return np.array([[field.scores["model"][(r, c)] for c in range(N)] for r in range(N)])


def cell_name(cell) -> str:
    """Language-neutral cell name: rows A-L, columns 1-12, e.g. C8."""
    return f"{chr(ord('A') + cell[0])}{cell[1] + 1}"


def latest(pattern: str):
    """(path, is_fake): newest real file matching pattern, else the newest fake one.

    Sensitivity runs (_set-...) are never shown.
    """
    files = sorted(OUT.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    files = [p for p in files if "_set-" not in p.name]
    real = [p for p in files if "FAKE" not in p.name]
    if real:
        return real[0], False
    return (files[0], True) if files else (None, False)


# ------------------------------------------------------------------ drawing
# Frames are drawn with Pillow: the background (thumbnails + score overlay + grid) is built
# once per field, then each frame only adds markers and drones. About 100x faster than
# matplotlib, so the animation stays smooth on a laptop.
GREEN, ORANGE, DRONE, LOST, RED = (0, 255, 127), (255, 140, 0), (0, 191, 255), (128, 128, 128), (198, 40, 40)


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


@st.cache_resource
def get_background(seed: int, show_heatmap: bool) -> Image.Image:
    field = get_field(seed)
    mosaic, _ = get_mosaic(seed)
    img = mosaic.copy()
    if show_heatmap:
        heat = matplotlib.colormaps["Reds"](score_grid(field))[..., :3].astype(np.float32)
        heat = np.kron(heat, np.ones((TILE, TILE, 1), dtype=np.float32))
        img = 0.55 * img + 0.45 * heat
    bg = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(bg)
    for k in range(N + 1):
        d.line([(k * TILE, 0), (k * TILE, N * TILE)], fill=(255, 255, 255), width=1)
        d.line([(0, k * TILE), (N * TILE, k * TILE)], fill=(255, 255, 255), width=1)
    return bg


def draw_frame(seed, show_heatmap, field, res, t) -> Image.Image:
    t = min(t, res.t_end)
    img = get_background(seed, show_heatmap).copy()
    d = ImageDraw.Draw(img)
    h = TILE // 2
    for (r, c) in res.verified_until(t):
        cx, cy = c * TILE + h, r * TILE + h
        if field.stressed[(r, c)]:
            rad = int(TILE * 0.36)
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=ORANGE, width=4)
        else:
            d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=GREEN)
    font = _font(14)
    for did, (r, c), alive in res.trace[t]:
        cx, cy = c * TILE + h, r * TILE + h
        tri = [(cx, cy - 18), (cx - 16, cy + 13), (cx + 16, cy + 13)]
        d.polygon(tri, fill=DRONE if alive else LOST, outline=(0, 0, 0))
        d.text((cx, cy + 3), str(did), fill=(255, 255, 255), font=font, anchor="mm")
    if not res.link_up[t]:
        w = N * TILE
        d.rectangle([w * 0.2, 6, w * 0.8, 40], fill=RED)
        d.text((w / 2, 23), "GROUND LINK LOST", fill=(255, 255, 255), font=_font(20), anchor="mm")
    return img


# ------------------------------------------------------------------ page
cfg = get_cfg()
df_scores, FAKE = get_scores()

st.title("Kezek: which plot to check first")
if FAKE:
    st.warning("Running on FAKE scores (outputs/scores.csv not found or is synthetic). "
               "Numbers on this screen are for testing only and must not be used in the deck.")

mission, results, report, cost = st.tabs(["Mission", "Results", "Cooperative report", "Cost"])

# ==================== TAB 1: MISSION ====================
with mission:
    c1, c2, c3, c4, c5 = st.columns([1, 2, 1.6, 1.2, 1.3])
    with c1:
        seed = int(st.number_input("Field seed", min_value=0, max_value=99, value=0, step=1))
    with c2:
        scen_label = st.selectbox("Scenario", list(SCENARIOS))
        scenario = SCENARIOS[scen_label]
        loss_share = None
        if scenario == "drone_lost":
            loss_share = st.slider("Drone 2 lost at (% of a full sweep)", 5, 90,
                                   int(cfg["event_at_share"] * 100), step=5)
    with c3:
        show_heatmap = st.toggle("Show AI score overlay", value=True)
        pause_at_25 = st.toggle(f"Pause at {cfg['d_cutoff']:.0%} of a full sweep", value=True)
    with c4:
        speed = st.slider("Animation delay (s)", 0.0, 0.20, 0.03, step=0.01)
    with c5:
        run_btn = st.button("▶ Run both", type="primary", use_container_width=True)
        cont_btn = st.button("⏩ Continue", use_container_width=True)

    field = get_field(seed)
    _, n_thumbs = get_mosaic(seed)
    key = (seed, scenario, loss_share)

    state = st.session_state.get("run")
    if state is None or state["key"] != key:
        tick = None
        if loss_share is not None:
            tick = max(1, round(loss_share / 100 * sweep_time(field.stressed, cfg)))
        state = {"key": key, "pair": run_pair(field, scenario, cfg, tick=tick), "t": 0}
        st.session_state["run"] = state
    pair = state["pair"]
    ts = pair["t_sweep"]
    left, right = pair["left"]["result"], pair["right"]["result"]
    t_last = max(left.t_end, right.t_end)
    t_pause = round(cfg["d_cutoff"] * ts)

    left_col, right_col = st.columns(2)
    with left_col:
        left_metric = st.empty()
        left_slot = st.empty()
    with right_col:
        right_metric = st.empty()
        right_slot = st.empty()
    banner_slot = st.empty()
    info_slot = st.empty()
    log_slot = st.empty()

    def render(t):
        pct = 100 * t / ts
        for side, metric, slot in (("left", left_metric, left_slot), ("right", right_metric, right_slot)):
            res = pair[side]["result"]
            title = PANEL_TITLES.get(pair[side]["title"], pair[side]["title"])
            metric.metric(f"{title} · mission {pct:.0f}%",
                          f"{res.found_at(t)} / {res.total_stressed} stressed found")
            slot.image(draw_frame(seed, show_heatmap, field, res, t), width=PANEL_PX)
        if not right.link_up[min(t, right.t_end)]:
            banner_slot.error("GROUND LINK LOST: central-only drones hold after their current cell. "
                              "Hybrid drones keep sharing claims among themselves.")
        else:
            banner_slot.empty()
        events = sorted({(e["tick"], f"{pair[s]['title']}: {e['text']}")
                         for s in ("left", "right") for e in pair[s]["result"].events_until(t)
                         if e["kind"] != "stalled"})
        log_slot.markdown("**Event log**\n\n" + "\n".join(
            f"- `{100 * tk / ts:3.0f}%` {txt}" for tk, txt in events) if events else "")

    def animate(start, stop):
        step = max(1, t_last // 120)
        for t in list(range(start, stop, step)) + [stop]:
            render(t)
            if speed:
                time.sleep(speed)
        state["t"] = stop

    if run_btn:
        animate(0, t_pause if pause_at_25 else t_last)
    elif cont_btn:
        animate(state["t"], t_last)
    else:
        render(state["t"])

    if pause_at_25 and state["t"] == t_pause and t_pause > 0:
        info_slot.info(
            f"⏸ Paused at {cfg['d_cutoff']:.0%} of a full sweep: "
            f"{pair['left']['title']} found {left.found_at(t_pause)}/{left.total_stressed}, "
            f"{pair['right']['title']} found {right.found_at(t_pause)}/{right.total_stressed}. "
            "Press Continue.")
    if n_thumbs < N * N:
        st.caption(f"{n_thumbs} of {N * N} thumbnails found in outputs/thumbs/. "
                   "Grey squares are placeholders until T2's thumbnails are copied in.")

# ==================== TAB 2: RESULTS ====================
with results:
    st.header("Results over held-out fields")
    st.caption("Every number here is read from the experiment files in outputs/. "
               "Nothing is typed in by hand.")

    def source_note(path, fake):
        st.caption(f"Source: `{path.name}`" + ("  ·  ⚠️ FAKE scores, not for the deck" if fake else ""))

    st.subheader("E1: discovery curves (row sweep vs NDVI order vs Kezek)")
    png, fake = latest("e1_*seeds*.png")
    if png:
        st.image(str(png), width=900)
        source_note(png, fake)
        csv = png.with_suffix(".csv")
        if csv.exists():
            e1 = pd.read_csv(csv)
            table = (e1.groupby("order")["d25"].median() * 100).round(1).rename(
                f"Median D{int(cfg['d_cutoff'] * 100)} (%)").to_frame()
            st.dataframe(table, use_container_width=True)
    else:
        st.info("No E1 results yet. T1 runs: `python scripts/run_e1.py`")

    st.subheader("E2: model vs NDVI on held-out test fields")
    e2, fake = latest("e2_*.csv")
    if e2:
        st.dataframe(pd.read_csv(e2), use_container_width=True)
        source_note(e2, fake)
    else:
        st.info("No E2 table yet. T2 writes `outputs/e2_<commit>.csv` (AUC and top-20% recall).")

    st.subheader("E3: link loss and drone loss")
    png, fake = latest("e3_*seeds*.png")
    if png:
        st.image(str(png), width=900)
        source_note(png, fake)
    else:
        st.info("No E3 results yet. T1 runs: `python scripts/run_e3.py`")

# ==================== TAB 3: COOPERATIVE REPORT ====================
with report:
    tpl = get_templates()
    lang_label = st.radio("Тил / Язык", ["Кыргызча", "Русский"], horizontal=True)
    lang = "ky" if lang_label == "Кыргызча" else "ru"
    st.markdown("<style>.kz-big{font-size:1.35rem;line-height:1.5}</style>", unsafe_allow_html=True)
    st.header(tpl["title"][lang])
    st.caption(f"Field seed {seed} (from the Mission tab) · top 5 cells by model score")

    field = get_field(seed)
    top5 = sorted(field.scores["model"].items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    bands = tpl["bands"]
    for cell, s in top5:
        kind = ("likely_stress" if s >= bands["likely_stress"]
                else "uncertain" if s >= bands["uncertain"] else "no_problem")
        text = tpl["messages"][kind][lang].format(cell=cell_name(cell))
        col_img, col_txt = st.columns([1, 4])
        with col_img:
            st.image(thumb(field.image_ids[cell], 128), width=110)
        with col_txt:
            st.markdown(f"<div class='kz-big'><b>{tpl['labels']['cell'][lang]} {cell_name(cell)}</b> · "
                        f"{tpl['labels']['score'][lang]}: {s:.2f}<br>{text}</div>",
                        unsafe_allow_html=True)
        st.divider()
    st.markdown(f"<div class='kz-big' style='padding:12px;background:#FFF3CD;border-left:6px solid #E0A800;"
                f"color:#5c4400;font-weight:bold'>⚠️ {tpl['footer'][lang]}</div>", unsafe_allow_html=True)

# ==================== TAB 4: COST ====================
with cost:
    st.header("Business case: cost per hectare per season")
    raw = get_raw_config().get("cost", {})

    def tagged_slider(key, label, lo, hi, step):
        e = raw[key]
        v = st.slider(label, lo, hi, e["value"], step=step)
        st.caption(f"Tag: **{e['tag']}** · {e['note']}")
        return v

    col_a, col_b = st.columns(2)
    with col_a:
        hectares = tagged_slider("hectares", "Hectares per cooperative", 5, 500, 5)
        inspections = tagged_slider("inspections_per_season", "Inspections per season", 1, 12, 1)
        op_cost = tagged_slider("operator_cost_kgs_per_ha",
                                "Operator cost per hectare per inspection (KGS)", 0, 1500, 25)
        fee = tagged_slider("kezek_fee_kgs_per_ha_season",
                            "Kezek software fee per hectare per season (KGS)", 0, 1000, 10)
    with col_b:
        per_ha = inspections * op_cost + fee
        st.metric("Cooperative cost per hectare per season", f"{per_ha:,.0f} KGS")
        st.metric("Whole cooperative per season", f"{per_ha * hectares:,.0f} KGS")
        anchor = raw["agrodrone_spraying_kgs_per_ha"]
        st.markdown(f"**Price anchor:** Agrodrone.kg charges {anchor['value']:,} KGS/ha for *spraying only* "
                    f"(tag: **{anchor['tag']}**, {anchor['note']}). It lists no inspection service.")
        st.caption("Formula: inspections × operator cost + Kezek fee. "
                   "Every input is an assumption until the interviews replace it.")
