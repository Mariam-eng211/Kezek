"""Shared helpers for every page of the Kezek app: data loading, colours, drawing, hardware.

Rule from the plan: every number on screen comes from a file in outputs/ or from the
simulator. Nothing is typed in by hand, and the app works with Wi-Fi off.
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
import yaml  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from kezek.config import load_config  # noqa: E402
from kezek.fields import build_field, fake_scores, load_scores  # noqa: E402
from kezek.sim import run_mission_full, sweep_time  # noqa: E402

OUT = ROOT / "outputs"
THUMBS = OUT / "thumbs"
N = 12
TILE = 48          # px per cell in drawn maps (12 x 48 = 576 px)
DEMO_SEED = 7      # the field closest to the median of E1 (Kezek 31.4% vs sweep 23.3%)

# Kezek palette (docs/BRAND.md): pine ink on steppe paper, apricot for the brand mark, and signal
# colours for what the drones know. Used by every chart and map.
C = {
    "ink": "#13261F", "muted": "#56655C", "paper": "#F1F3EC", "panel": "#E1E7DA", "line": "#C3CCBC",
    "accent": "#EE6A2E", "brand": "#2B6A4C", "stress": "#C4472C", "likely": "#E3A33B", "healthy": "#4F9A5E",
    "drone": "#2E63B0", "lost": "#8A918C", "alert": "#B3261E", "sweep": "#7C877F", "ndvi": "#5B8DB8",
}
RGB = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in C.items()}

STRESS_CLASSES = ["drydown", "nutrient_deficiency", "weed_cluster", "water"]
ASSETS = ROOT / "app" / "assets"


# ------------------------------------------------------------------ look and feel
# One typeface (Golos Text, see .streamlit/config.toml), big plain headings, thin rules instead of
# boxes, pill buttons, navigation in a top bar. No emoji or icons, no shadows, no glass.
CSS = f"""
<style>
  [data-testid="stMainMenu"], [data-testid="stAppDeployButton"], [data-testid="stDecoration"],
  [data-testid="stStatusWidget"], [data-testid="stHeaderActionElements"] {{display: none !important;}}
  header[data-testid="stHeader"] {{background: {C['paper']}; border-bottom: 1px solid {C['line']};}}
  [data-testid="stElementContainer"]:has(style) {{display: none;}}
  .block-container {{padding-top: 6rem; padding-bottom: 5rem; max-width: 1360px;}}
  [data-testid="stHeaderLogo"] img, [data-testid="stLogo"] {{height: 1.7rem; max-height: 1.7rem;}}
  [data-testid="stTopNavLink"] {{background: transparent !important; border-radius: 0 !important;}}
  [data-testid="stTopNavLink"][aria-current="page"] {{box-shadow: inset 0 -2px 0 {C['accent']};}}
  [data-testid="stTopNavLink"][aria-current="page"] p {{font-weight: 500;}}
  h1, h2, h3, h4 {{letter-spacing: -0.03em; font-weight: 500 !important; color: {C['ink']};}}
  h3 {{margin-top: 1.4rem;}}
  .kz-title {{font-size: clamp(2.5rem, 4.6vw, 3.8rem); font-weight: 500; letter-spacing: -0.045em;
             line-height: 1.0; margin: 0 0 .7rem 0; color: {C['ink']};}}
  .kz-sub {{font-size: 1.3rem !important; color: {C['ink']}; max-width: 46rem; line-height: 1.4; margin: 0 0 .7rem 0;
           letter-spacing: -0.015em;}}
  .kz-intro {{font-size: 1.02rem !important; color: {C['muted']}; max-width: 46rem; line-height: 1.55; margin: 0 0 1.8rem 0;}}
  .kz-demo {{display: inline-block; font-size: .8rem; color: {C['alert']}; border: 1px solid {C['alert']};
            border-radius: 999px; padding: .1rem .7rem; margin: 0 0 1.2rem 0;}}
  .kz-lede {{font-size: 1.05rem; color: {C['muted']}; max-width: 46rem; line-height: 1.55;}}
  .kz-card {{border-top: 1px solid {C['ink']}; padding-top: .85rem; height: 100%;}}
  .kz-card h4 {{margin: 0 0 .35rem 0; font-size: 1.05rem; letter-spacing: -0.01em;}}
  .kz-card p {{margin: 0; color: {C['muted']}; font-size: .95rem; line-height: 1.5;}}
  .kz-big {{font-size: clamp(2.6rem, 4.2vw, 3.7rem); font-weight: 400; color: {C['ink']}; line-height: 1;
           letter-spacing: -0.045em; margin: .5rem 0 .6rem 0; font-variant-numeric: tabular-nums;}}
  .kz-big small {{font-size: .36em; color: {C['muted']}; font-weight: 400; letter-spacing: 0; margin-left: .25rem;}}
  .kz-tag {{display: inline-block; font-size: .72rem; padding: .05rem .5rem; border-radius: 999px;
           border: 1px solid {C['line']}; color: {C['muted']}; margin-left: .35rem; vertical-align: middle;}}
  .kz-step {{color: {C['muted']}; font-size: .85rem; font-variant-numeric: tabular-nums;}}
  .kz-legend span {{display: inline-flex; align-items: center; margin-right: 1.2rem; font-size: .9rem;
                   color: {C['muted']};}}
  .kz-legend i {{width: 11px; height: 11px; border-radius: 50%; margin-right: .45rem; display: inline-block;}}
  .kz-note {{border-top: 1px solid {C['line']}; border-bottom: 1px solid {C['line']}; padding: .9rem 0;
            color: {C['ink']}; font-size: .95rem; line-height: 1.55;}}
  .kz-banner {{display: inline-block; background: {C['alert']}; color: #fff; padding: .5rem 1.2rem;
              border-radius: 999px; font-weight: 500;}}
  [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-primary"],
  [data-testid="stDownloadButton"] button {{
      text-transform: uppercase; letter-spacing: .05em; font-weight: 500; padding: .6rem 1.4rem;
      border: 1.5px solid {C['ink']} !important;}}
  [data-testid="stBaseButton-secondary"], [data-testid="stDownloadButton"] button {{background: transparent;}}
  [data-testid="stBaseButton-secondary"]:hover, [data-testid="stDownloadButton"] button:hover {{
      background: {C['ink']}; color: {C['paper']};}}
  [data-testid="stBaseButton-primary"] {{background: {C['ink']}; color: {C['paper']};}}
  [data-testid="stBaseButton-primary"]:hover {{background: #000; color: #fff;}}
  [data-testid="stBaseButton-secondary"] p, [data-testid="stBaseButton-primary"] p,
  [data-testid="stDownloadButton"] button p {{font-size: .82rem;}}
  [data-testid="stMetricLabel"] p {{font-size: .85rem; color: {C['muted']};}}
  [data-testid="stMetricValue"] {{letter-spacing: -0.03em;}}
  [data-testid="stExpander"] details {{border: 0; border-top: 1px solid {C['line']}; border-radius: 0;}}
  [data-testid="stExpander"] summary {{padding-left: 0;}}
  [data-testid="stPageLink"] a {{padding-left: 0;}}
  [data-testid="stPageLink"] a p {{font-weight: 500;}}
  [data-testid="stNavSectionHeader"] {{text-transform: none; letter-spacing: 0; font-weight: 500;}}
</style>
"""


# Neutral notes under metrics: no up/down arrow where the Streamlit version supports it.
NOARROW = {"delta_arrow": "off"} if "delta_arrow" in __import__("inspect").signature(st.metric).parameters else {}


# Motion: cards rise in, big numbers count up (CSS only, no JavaScript). Switched off for people who
# ask their system for reduced motion. Counters need @property (Chrome, Edge, Safari 16.4+, Firefox 128+);
# older browsers simply show the final number.
ANIM_CSS = """
<style>
  @property --kz-n { syntax: '<integer>'; initial-value: 0; inherits: false; }
  .kz-count { counter-reset: kzn var(--kz-n); --kz-n: var(--kz-to); }
  .kz-count::before { content: counter(kzn); }
  @keyframes kz-up { from { opacity: 0; transform: translateY(16px); } to { opacity: 1; transform: none; } }
  @keyframes kz-count { from { --kz-n: 0; } to { --kz-n: var(--kz-to); } }
  @keyframes kz-grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
  @keyframes kz-pop { from { opacity: 0; transform: translate(-50%, 0) scale(.6); }
                      to { opacity: 1; transform: translate(-50%, 0) scale(1); } }
  .kz-rings { position: relative; height: 340px; max-width: 360px; margin: 0 auto; }
  .kz-ring { position: absolute; left: 50%; bottom: 0; transform: translate(-50%, 0); border-radius: 50%;
             display: flex; justify-content: center; text-align: center; box-sizing: border-box; }
  .kz-ring > span { margin-top: 14px; font-size: .85rem; line-height: 1.25; }
  .kz-ring b { display: block; font-size: 1.35rem; font-weight: 500; letter-spacing: -.01em; }
  .kz-bar { height: 10px; border-radius: 999px; background: #E1E7DA; overflow: hidden; margin: .35rem 0 .15rem 0; }
  .kz-bar i { display: block; height: 100%; border-radius: 999px; transform-origin: left center; }
  .kz-stat { border-top: 1px solid #13261F; padding-top: .85rem; height: 100%; }
  .kz-stat .kz-big { margin: .35rem 0 .45rem 0; }
  .kz-stat p { margin: 0; color: #56655C; font-size: .95rem; line-height: 1.5; }
  .kz-kicker { color: #56655C; font-size: .85rem; letter-spacing: .02em; }
  .kz-matrix td, .kz-matrix th { padding: .55rem .7rem; border-bottom: 1px solid #C3CCBC; text-align: left;
                                  vertical-align: top; font-size: .93rem; }
  .kz-matrix th { font-weight: 500; color: #56655C; }
  .kz-matrix tr.kz-us td { background: #E1E7DA; font-weight: 500; }
  .kz-matrix { border-collapse: collapse; width: 100%; }
  .kz-yes { color: #2B6A4C; font-weight: 500; } .kz-no { color: #C4472C; } .kz-part { color: #B07A1E; }
  @media (prefers-reduced-motion: no-preference) {
    .kz-card, .kz-stat { animation: kz-up .8s cubic-bezier(.2, .7, .2, 1) both; }
    .kz-count { animation: kz-count 1.8s cubic-bezier(.2, .7, .2, 1) both; }
    .kz-bar i { animation: kz-grow 1.4s cubic-bezier(.2, .7, .2, 1) both; }
    .kz-ring { animation: kz-pop .9s cubic-bezier(.2, .7, .2, 1) both; }
  }
</style>
"""


def style():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(ANIM_CSS, unsafe_allow_html=True)


def count(value: float, suffix: str = "", prefix: str = "") -> str:
    """HTML for a number that counts up from 0 to round(value). Use inside .kz-big."""
    n = int(round(value))
    return f"{prefix}<span class='kz-count' style='--kz-to:{n}' aria-label='{n}{suffix}'></span>{suffix}"


def stat(kicker: str, value: float, suffix: str = "", body: str = "", vs: str = "", delay: float = 0.0,
         prefix: str = "", decimals: int = 0) -> str:
    """A card with a small label, a big counting number, an optional 'vs' note and one line of text.
    With decimals > 0 the number is shown as it is (CSS can only count whole numbers)."""
    vs_html = f"<small style='white-space:nowrap'>{vs}</small>" if vs else ""
    num = f"{prefix}{value:.{decimals}f}{suffix}" if decimals else count(value, suffix, prefix)
    return (f"<div class='kz-stat' style='animation-delay:{delay:.2f}s'><div class='kz-kicker'>{kicker}</div>"
            f"<div class='kz-big'>{num} {vs_html}</div><p>{body}</p></div>")


def bar(share: float, colour: str, label: str, value_text: str, delay: float = 0.0) -> str:
    """One labelled horizontal bar that grows in. share in 0..1."""
    w = max(0.0, min(1.0, float(share))) * 100
    return (f"<div style='margin:.55rem 0'><div style='display:flex;justify-content:space-between;"
            f"font-size:.93rem'><span>{label}</span><b style='font-weight:500'>{value_text}</b></div>"
            f"<div class='kz-bar'><i style='width:{w:.1f}%;background:{colour};animation-delay:{delay:.2f}s'>"
            f"</i></div></div>")


def header(title: str, sub: str | None = None, intro: str | None = None,
           field: bool = False, lang: bool = False):
    """Page title, the page's question in one line, a short intro, and (on pages that use them)
    a small Field / language button on the right instead of a sidebar."""
    if field or lang:
        left, right = st.columns([1, 0.2], vertical_alignment="top")
        with right:
            settings(field=field, lang=lang)
    else:
        left = st.container()
    with left:
        html = f"<h1 class='kz-title'>{title}</h1>"
        html += f"<p class='kz-sub'>{sub}</p>" if sub else ""
        html += f"<p class='kz-intro'>{intro}</p>" if intro else ""
        st.markdown(html, unsafe_allow_html=True)
    if get_scores()[1]:
        st.markdown("<span class='kz-demo'>Demo data: fake scores, not for the deck</span>",
                    unsafe_allow_html=True)


def _copy(src: str, dst: str):
    st.session_state[dst] = st.session_state[src]


def settings(field: bool = True, lang: bool = False):
    """Field number and report language. They live in session_state ("seed", "lang") so they keep
    their value on pages that do not show the button."""
    ss = st.session_state
    ss.setdefault("seed", DEMO_SEED)
    ss.setdefault("lang", "Русский")
    label = f"Field {ss['seed']}" + (f" · {'RU' if ss['lang'] == 'Русский' else 'EN'}" if lang else "")
    with st.popover(label, width="stretch", key="kz_settings"):
        if field:
            ss["_w_seed"] = ss["seed"]
            st.number_input("Field", min_value=0, max_value=99, step=1, key="_w_seed",
                            on_change=_copy, args=("_w_seed", "seed"),
                            help="Each number builds a different 12 x 12 field from 144 held-out test "
                                 "images. Field 7 is the demo field (closest to the median result).")
        if lang:
            ss["_w_lang"] = ss["lang"]
            st.radio("Report language", ["Русский", "English"], key="_w_lang", horizontal=True,
                     on_change=_copy, args=("_w_lang", "lang"))
        _, n_thumbs = get_mosaic(ss["seed"])
        if n_thumbs < N * N:
            st.caption(f"Photos: {n_thumbs}/144 found in outputs/thumbs")
        link = get_link()
        if link is not None:
            snap = link.snapshot()
            alive = [d for d, s in snap["drones"].items() if s["alive"]]
            st.caption(f"Hardware: {link.name}, boards alive: {alive or 'none'}, "
                       f"link {'up' if snap['link_up'] else 'CUT'}")


@st.cache_resource
def asset_text(name: str) -> str:
    return (ASSETS / name).read_text(encoding="utf-8")


def lede(text: str):
    st.markdown(f"<div class='kz-lede'>{text}</div>", unsafe_allow_html=True)


def card(title: str, body: str):
    st.markdown(f"<div class='kz-card'><h4>{title}</h4><p>{body}</p></div>", unsafe_allow_html=True)


def legend(items: list[tuple[str, str]]):
    html = "".join(f"<span><i style='background:{col}'></i>{label}</span>" for col, label in items)
    st.markdown(f"<div class='kz-legend'>{html}</div>", unsafe_allow_html=True)


def tag(text: str) -> str:
    return f"<span class='kz-tag'>{text}</span>"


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
def get_detail() -> pd.DataFrame | None:
    """T2's scores_detail.csv: per-class share of each image (ground truth, from the masks).

    Used only to name the problem a drone *confirmed* on a verified cell, never for ranking.
    """
    path = OUT / "scores_detail.csv"
    if not path.exists():
        return None
    return pd.read_csv(path).set_index("image_id")


@st.cache_resource
def get_templates() -> dict:
    return yaml.safe_load((ROOT / "app" / "templates.yaml").read_text(encoding="utf-8"))


@st.cache_resource
def get_field(seed: int):
    """Same field as E1 for the same seed (T1's build_field)."""
    df, _ = get_scores()
    return build_field(df, seed, N)


@st.cache_resource
def get_t_sweep(seed: int) -> int:
    return sweep_time(get_field(seed).stressed, get_cfg())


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


def commit_of(path: Path | None) -> str:
    """'10dc791' from 'e1_10dc791_seeds0-19.csv'."""
    if path is None:
        return "?"
    m = re.match(r"e\d_([0-9a-z]+?)(-dirty)?_", path.name + "_")
    return m.group(1) if m else "?"


@st.cache_data
def headline_numbers() -> dict:
    """The three deck numbers, read from the newest result files. Missing ones are None."""
    out = {"e1": None, "e2": None, "e3": None}
    p, fake = latest("e1_*seeds*[0-9].csv")
    if p is not None:
        d = pd.read_csv(p)
        med = d.groupby("order")["d25"].median()
        kz = [o for o in med.index if o.startswith("Kezek")]
        if kz and "Row sweep" in med:
            out["e1"] = {"kezek": med[kz[0]], "sweep": med["Row sweep"], "ndvi": med.get("NDVI order"),
                         "n_fields": d["seed"].nunique(), "file": p.name, "fake": fake,
                         "wins": int((lambda pv: (pv[kz[0]] > pv["Row sweep"]).sum())(
                             d.pivot(index="seed", columns="order", values="d25")))}
    p, fake = latest("e2_*.csv")
    if (OUT / "v2_v3_compare.csv").exists():     # T2's v3 handoff: one row each for NDVI, v2 and v3
        p, fake = OUT / "v2_v3_compare.csv", False
    if p is not None:
        d = pd.read_csv(p)
        models = d[d["scorer"].str.startswith("Model")]
        want = "v3" if get_cfg().get("kezek_scorer") == "model_v3" else "v2"
        if "model" in d.columns and (models["model"] == want).any():
            models = models[models["model"] == want]
        model = models.iloc[0]
        ndvi = d[d["scorer"].str.startswith("NDVI")].iloc[0]
        out["e2"] = {"auc_model": model["auc"], "auc_ndvi": ndvi["auc"],
                     "prec_model": model["precision_top20"], "prec_ndvi": ndvi["precision_top20"],
                     "rec_model": model["recall_top20"], "rec_ndvi": ndvi["recall_top20"],
                     "rec_max": model.get("max_possible_recall_top20"),
                     "n_images": int(model["n_test_images"]), "n_fields": int(model["n_test_fields"]),
                     "stressed_share": model["stressed_share"], "file": p.name, "fake": fake,
                     "model": str(model.get("model", "v2")),
                     "val_auc": float(model["val_auc"]) if "val_auc" in model and pd.notna(model["val_auc"]) else None}
    p, fake = latest("e3_*seeds*[0-9].csv")
    if p is not None:
        d = pd.read_csv(p)
        med = d.groupby("scenario")["stressed_by_tsweep"].median()
        out["e3"] = {k: med.get(k) for k in med.index}
        out["e3"].update({"file": p.name, "fake": fake, "n_fields": d["seed"].nunique()})
    return out


@st.cache_data
def soil_test() -> dict | None:
    """E4 (T2): AUC on normal vs lighter soil for ndvi, v2 and v3, from e4_summary.csv (wide) or
    e4_*.csv in the long form (model, soil, auc). None when T2 has not run E4."""
    p = OUT / "e4_summary.csv"
    if not p.exists():
        p, _ = latest("e4_*.csv")
    if p is None or not p.exists():
        return None
    d = pd.read_csv(p)
    if {"model", "normal", "lighter_soil"} <= set(d.columns):
        rows = {r["model"]: {"normal": float(r["normal"]), "lighter": float(r["lighter_soil"])} for _, r in d.iterrows()}
        verdict = str(d["verdict"].iloc[0]) if "verdict" in d.columns else ""
    elif {"model", "soil", "auc"} <= set(d.columns):
        piv = d.pivot_table(index="model", columns="soil", values="auc", aggfunc="median")
        rows = {m: {"normal": float(piv.at[m, "normal"]), "lighter": float(piv.at[m, "lighter"])} for m in piv.index}
        verdict = ""
    else:
        return None
    for r in rows.values():
        r["drop"] = r["normal"] - r["lighter"]
    if not verdict and {"v2", "v3"} <= set(rows):      # long form has no verdict: apply the config pass mark
        ratio = float(((get_raw_config().get("t2") or {}).get("e4_pass_ratio") or {}).get("value", 0.5))
        verdict = "PASS" if rows["v3"]["drop"] <= ratio * max(rows["v2"]["drop"], 0) else "FAIL"
    return {"models": rows, "verdict": verdict, "file": p.name, "fake": "FAKE" in p.name}


@st.cache_data
def satellite_screen() -> dict | None:
    """T2's simulated satellite screen (10 m NDVI from the aerial images), test split. None if absent."""
    p = OUT / "satellite_screen.csv"
    if not p.exists():
        return None
    d = pd.read_csv(p)
    row = d[d["split"] == "test"]
    if row.empty:
        return None
    r = row.iloc[0]
    return {"precision": float(r["screen_precision"]), "recall": float(r["screen_recall"]),
            "stressed_share": float(r["stressed_share"]), "lift": float(r["lift_vs_random"]),
            "flagged_share": float(r["flagged_share"]), "pixel_m": float(r["pixel_m"]),
            "crops": int(r["crops"]), "fields": int(r["fields"]), "file": p.name}


@st.cache_data
def e2_report() -> dict:
    """Validation details from T2's e2_report_<commit>.md (seed spread, interval, splits)."""
    p, _ = latest("e2_report_*.md")
    if p is None:
        return {}
    text = p.read_text(encoding="utf-8")
    out = {"file": p.name, "text": text}
    m = re.search(r"Validation AUC: model ([\d.]+), NDVI ([\d.]+)", text)
    if m:
        out["val_model"], out["val_ndvi"] = float(m.group(1)), float(m.group(2))
    m = re.search(r"spread ([\d.]+)\)", text)
    if m:
        out["spread"] = float(m.group(1))
    m = re.search(r"Test AUC gap, field-bootstrap 90% interval: ([+\-\d.]+) to ([+\-\d.]+)", text)
    if m:
        out["test_gap_lo"], out["test_gap_hi"] = float(m.group(1)), float(m.group(2))
    m = re.search(r"Best settings: (\{.*\})", text)
    if m:
        out["params"] = m.group(1)
    out["splits"] = re.findall(r"\| (train|val|test) \| (\d+) \| (\d+) \| ([\d.]+)% \|", text)
    out["kill_passed"] = "Kill criterion" in text and "passed" in text
    out["alarms"] = (re.search(r"Leakage alarms: (.*)", text) or [None, "?"])[1]
    return out


@st.cache_data
def model_timing() -> str | None:
    """T2's measured line from scripts/time_model.py, e.g. '1000 images: 41.2 ms per image ...'."""
    p = OUT / "timing.txt"
    return p.read_text(encoding="utf-8").strip() if p.exists() else None


@st.cache_data
def oracle_ceiling(n_fields: int = 20) -> float:
    """Median D25 if the drones knew the true labels (score = 1 for stressed): the best any
    scorer could do with this planner. Computed by the simulator, not typed in."""
    cfg = get_cfg()
    vals = []
    for seed in range(n_fields):
        f = get_field(seed)
        perfect = {cell: float(s) for cell, s in f.stressed.items()}
        res = run_mission_full(perfect, f.stressed, cfg, "priority", "hybrid")
        ts = sweep_time(f.stressed, cfg)
        vals.append(res.found_at(int(cfg["d_cutoff"] * ts)) / max(res.total_stressed, 1))
    return float(np.median(vals))


def cell_name(cell) -> str:
    """Rows A-L, columns 1-12, e.g. C8."""
    return f"{chr(ord('A') + cell[0])}{cell[1] + 1}"


def stress_type(image_id: str) -> str | None:
    """Dominant stress class on this image (ground truth), or None if unknown/none."""
    d = get_detail()
    if d is None or image_id not in d.index:
        return None
    row = d.loc[image_id]
    shares = {c: float(row.get(f"share_{c}", 0) or 0) for c in STRESS_CLASSES}
    best = max(shares, key=shares.get)
    return best if shares[best] > 0 else None


def priority_rank(field) -> dict:
    """{cell: 1..144} by AI score, 1 = check first."""
    order = sorted(field.scores["model"].items(), key=lambda kv: (-kv[1], kv[0]))
    return {cell: i + 1 for i, (cell, _) in enumerate(order)}


# ------------------------------------------------------------------ images
def thumb(image_id: str, size: int = TILE) -> np.ndarray:
    """Thumbnail from outputs/thumbs/, or a neutral tile if it is missing.

    The placeholder is never coloured by the true label: that would show the answer.
    """
    path = THUMBS / f"{image_id}.png"
    if path.exists():
        img = Image.open(path).convert("RGB").resize((size, size))
        return np.asarray(img, dtype=np.float32) / 255.0
    return np.full((size, size, 3), 0.86, dtype=np.float32)


def thumb_image(image_id: str, size: int = 128) -> Image.Image:
    return Image.fromarray((thumb(image_id, size) * 255).astype(np.uint8))


@st.cache_resource
def get_mosaic(seed: int) -> tuple[np.ndarray, int]:
    field = get_field(seed)
    mosaic = np.zeros((N * TILE, N * TILE, 3), dtype=np.float32)
    found = 0
    for (r, c), image_id in field.image_ids.items():
        found += (THUMBS / f"{image_id}.png").exists()
        mosaic[r * TILE:(r + 1) * TILE, c * TILE:(c + 1) * TILE] = thumb(image_id)
    return mosaic, found


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def _priority_rgb(score: float) -> np.ndarray:
    """AI priority as a warm overlay: pale sage (low) -> amber -> red-orange (high)."""
    lo, mid, hi = np.array([234, 238, 227]), np.array(RGB["likely"]), np.array(RGB["stress"])
    s = float(np.clip(score, 0, 1))
    col = lo + (mid - lo) * (s / 0.6) if s < 0.6 else mid + (hi - mid) * ((s - 0.6) / 0.4)
    return col / 255.0


@st.cache_resource
def get_background(seed: int, show_heatmap: bool) -> Image.Image:
    field = get_field(seed)
    mosaic, _ = get_mosaic(seed)
    img = mosaic.copy()
    if show_heatmap:
        heat = np.zeros_like(img)
        for (r, c), s in field.scores["model"].items():
            heat[r * TILE:(r + 1) * TILE, c * TILE:(c + 1) * TILE] = _priority_rgb(s)
        img = 0.5 * img + 0.5 * heat
    bg = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(bg)
    for k in range(N + 1):
        d.line([(k * TILE, 0), (k * TILE, N * TILE)], fill=(255, 255, 255), width=1)
        d.line([(0, k * TILE), (N * TILE, k * TILE)], fill=(255, 255, 255), width=1)
    return bg


def draw_frame(seed, show_heatmap, field, res, t) -> Image.Image:
    """One animation frame: photos (+ AI overlay), checked cells, drones, link banner.

    In proof mode (v3) a found plot changes as it goes through the loop: red ring = found,
    farmer alerted; amber ring = treated, waiting for its proof flight; green disc with a tick =
    fix proven; red disc with "!" = still stressed after every treatment, sent to a sprayer.
    """
    t = min(t, res.t_end)
    img = get_background(seed, show_heatmap).copy()
    d = ImageDraw.Draw(img)
    h = TILE // 2
    states = res.proof_states(t) if getattr(res, "proof", False) else {}
    for (r, c) in res.verified_until(t):
        cx, cy = c * TILE + h, r * TILE + h
        st_ = states.get((r, c))
        if st_ == "fixed":
            rad = int(TILE * 0.36)
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=RGB["likely"], width=5)
            d.ellipse([cx - rad + 5, cy - rad + 5, cx + rad - 5, cy + rad - 5], outline=(255, 255, 255), width=1)
        elif st_ == "proven":
            rad = int(TILE * 0.3)
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=RGB["healthy"], outline=(255, 255, 255), width=2)
            d.line([(cx - 7, cy + 1), (cx - 2, cy + 6), (cx + 8, cy - 6)], fill=(255, 255, 255), width=3)
        elif st_ == "escalated":
            rad = int(TILE * 0.3)
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=RGB["alert"], outline=(255, 255, 255), width=2)
            d.text((cx, cy), "!", fill=(255, 255, 255), font=_font(18), anchor="mm")
        elif field.stressed[(r, c)]:
            rad = int(TILE * 0.36)
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=RGB["stress"], width=4)
            d.ellipse([cx - rad + 4, cy - rad + 4, cx + rad - 4, cy + rad - 4], outline=(255, 255, 255), width=1)
        else:
            d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=RGB["healthy"], outline=(255, 255, 255))
    font = _font(14)
    for did, (r, c), alive in res.trace[t]:
        cx, cy = c * TILE + h, r * TILE + h
        tgt = res.targets[t].get(did) if alive else None
        if tgt is not None and tgt != (r, c):
            tx, ty = tgt[1] * TILE + h, tgt[0] * TILE + h
            d.line([(cx, cy), (tx, ty)], fill=RGB["drone"], width=2)
        tri = [(cx, cy - 17), (cx - 15, cy + 12), (cx + 15, cy + 12)]
        d.polygon(tri, fill=RGB["drone"] if alive else RGB["lost"], outline=(255, 255, 255))
        d.text((cx, cy + 3), str(did), fill=(255, 255, 255), font=font, anchor="mm")
    if not res.link_up[t]:
        w = N * TILE
        d.rectangle([w * 0.18, 6, w * 0.82, 40], fill=RGB["alert"])
        d.text((w / 2, 23), "GROUND LINK LOST", fill=(255, 255, 255), font=_font(20), anchor="mm")
    return img


def cell_status(field, res, t) -> dict:
    """{cell: 'stress' | 'healthy' | 'open'} at tick t."""
    done = res.verified_until(min(t, res.t_end))
    return {cell: ("stress" if field.stressed[cell] else "healthy") if cell in done else "open"
            for cell in field.image_ids}


def farm_map(seed: int, res, t: int, labels: bool = True) -> Image.Image:
    """Farmer's map: photo of each plot tinted by what is known, with A-L / 1-12 labels."""
    field = get_field(seed)
    mosaic, _ = get_mosaic(seed)
    status = cell_status(field, res, t)
    rank = priority_rank(field)
    img = mosaic.copy()
    for (r, c), s in status.items():
        sl = (slice(r * TILE, (r + 1) * TILE), slice(c * TILE, (c + 1) * TILE))
        if s == "stress":
            img[sl] = 0.35 * img[sl] + 0.65 * np.array(RGB["stress"]) / 255
        elif s == "healthy":
            img[sl] = 0.55 * img[sl] + 0.45 * np.array(RGB["healthy"]) / 255
        elif rank[(r, c)] <= 30:   # not checked yet, but the AI ranks it high
            img[sl] = 0.45 * img[sl] + 0.55 * np.array(RGB["likely"]) / 255
        else:
            img[sl] = 0.6 * img[sl] + 0.4 * 0.92
    pad = 26 if labels else 0
    canvas = Image.new("RGB", (N * TILE + pad, N * TILE + pad), RGB["paper"])
    canvas.paste(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)), (pad, pad))
    d = ImageDraw.Draw(canvas)
    for k in range(N + 1):
        d.line([(pad + k * TILE, pad), (pad + k * TILE, pad + N * TILE)], fill=(255, 255, 255), width=1)
        d.line([(pad, pad + k * TILE), (pad + N * TILE, pad + k * TILE)], fill=(255, 255, 255), width=1)
    if labels:
        f = _font(13)
        for k in range(N):
            d.text((pad + k * TILE + TILE / 2, pad / 2), str(k + 1), fill=RGB["muted"], font=f, anchor="mm")
            d.text((pad / 2, pad + k * TILE + TILE / 2), chr(65 + k), fill=RGB["muted"], font=f, anchor="mm")
    for (r, c), s in status.items():
        if s == "stress":
            cx, cy = pad + c * TILE + TILE // 2, pad + r * TILE + TILE // 2
            d.text((cx, cy), "!", fill=(255, 255, 255), font=_font(22), anchor="mm")
    return canvas


# ------------------------------------------------------------------ hardware
def hw_cfg() -> dict:
    raw = get_raw_config().get("hardware", {})
    return {k: v["value"] for k, v in raw.items()}


def get_link():
    """The active hardware link (VirtualLink or SerialLink), or None when hardware is off."""
    return st.session_state.get("hw_link")


def set_link(link):
    old = st.session_state.get("hw_link")
    if old is not None and old is not link:
        old.close()
    st.session_state["hw_link"] = link


# ------------------------------------------------------------------ settings
def lang() -> str:
    """Report language set with the Field button on the farmer dashboard: 'ru' or 'en'."""
    return "ru" if st.session_state.get("lang", "Русский") == "Русский" else "en"


def now_str() -> str:
    return time.strftime("%Y-%m-%d %H:%M")
