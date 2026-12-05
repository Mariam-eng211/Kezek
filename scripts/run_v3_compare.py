"""v2 vs v3: re-run E1 to E3 with the v2 model and T2's soil-robust v3 model, side by side.

Same 20 seeds as the headline runs. One table with:
  E2 (test rows): AUC and precision in the top 20%, for NDVI, v2 and v3
  E1: share of stressed cells verified by 25% of a sweep (median of fields)
  E3: share of stressed cells verified by T_sweep with no event, link loss and drone loss
  E4: AUC on normal vs lighter soil, read from T2's outputs/e4_*.csv when it exists

Writes outputs/v3_compare_<commit>_seeds0-19.csv and .md (the .md goes to T3 for the Evidence
page and to Business for the deck) and prints which scorer the app should use.

Rule (taskbook): switch experiments.kezek_scorer to model_v3 only if v3 is not worse than v2
on E1 and on any E3 scenario (worse = more than 1 point lower). Otherwise keep model.

    python scripts/run_v3_compare.py            # needs score_model_v3 in outputs/scores.csv
    python scripts/run_v3_compare.py --fake     # synthetic scores, outputs marked FAKE

E4 file contract (T2 writes it): columns model (ndvi | v2 | v3), soil (normal | lighter), auc.
"""
from __future__ import annotations

import time
from pathlib import Path

from _common import (base_parser, commit_tag, load_scores_or_exit, out_name,  # noqa: E402
                     parse_sets, set_tag, stamp)  # noqa: E402  (sets sys.path)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import run_e1  # noqa: E402
import run_e3  # noqa: E402
from kezek.config import load_config  # noqa: E402
from kezek.fields import has_scorer  # noqa: E402

TOLERANCE = 0.01          # "worse" = more than 1 percentage point lower
E3_KEEP = ["No event", "Link loss, hybrid", "Drone loss, hybrid", "Link loss, central-only"]


def auc(y, s) -> float:
    """Rank AUC without sklearn (same number as sklearn's roc_auc_score)."""
    y = np.asarray(y).astype(int)
    s = np.asarray(s, dtype=float)
    pos, neg = y.sum(), len(y) - y.sum()
    if pos == 0 or neg == 0:
        return float("nan")
    ranks = pd.Series(s).rank(method="average").to_numpy()
    return float((ranks[y == 1].sum() - pos * (pos + 1) / 2) / (pos * neg))


def top_precision(y, s, frac: float = 0.20) -> float:
    """Share of the top `frac` of images by score that are really stressed."""
    y = np.asarray(y).astype(int)
    k = max(1, int(round(frac * len(y))))
    top = np.argsort(-np.asarray(s, dtype=float), kind="stable")[:k]
    return float(y[top].mean())


def e2_rows(df: pd.DataFrame, top_share: float) -> list[dict]:
    t = df[df["split"] == "test"]
    out = []
    for metric, fn in (("E2 AUC (test images)", auc),
                       (f"E2 precision in top {top_share:.0%}", lambda y, s: top_precision(y, s, top_share))):
        out.append({"metric": metric, "ndvi": fn(t["label"], t["score_ndvi"]),
                    "v2": fn(t["label"], t["score_model"]), "v3": fn(t["label"], t["score_model_v3"])})
    return out


def sim_rows(df: pd.DataFrame, cfg: dict, seeds) -> list[dict]:
    meds = {}
    for tag, scorer in (("v2", "model"), ("v3", "model_v3")):
        c = dict(cfg, kezek_scorer=scorer)
        e1, _ = run_e1.run(df, c, seeds)
        wide = e1.pivot(index="seed", columns="order", values="d25").dropna()
        meds[tag] = {"e1": float(wide[f"Kezek ({scorer})"].median()),
                     "sweep": float(wide["Row sweep"].median())}
        e3 = run_e3.run(df, c, seeds)
        for lab, v in e3.groupby("scenario")["stressed_by_tsweep"].median().items():
            meds[tag][lab] = float(v)
    cut = f"{cfg['d_cutoff']:.0%}"
    rows = [{"metric": f"E1 stressed verified by {cut} of a sweep (row sweep {meds['v2']['sweep']:.1%})",
             "v2": meds["v2"]["e1"], "v3": meds["v3"]["e1"], "decides": True}]
    for lab in E3_KEEP:
        rows.append({"metric": f"E3 {lab}: stressed verified by T_sweep", "v2": meds["v2"][lab],
                     "v3": meds["v3"][lab], "decides": lab != "Link loss, central-only"})
    return rows


def latest_e4(out: Path, fake: bool) -> Path | None:
    files = sorted(out.glob("e4_*.csv"), key=lambda p: p.stat().st_mtime)
    files = [p for p in files if ("FAKE" in p.name) == fake]
    return files[-1] if files else None


def e4_rows(path: Path | None) -> list[dict]:
    if path is None:
        return []
    e4 = pd.read_csv(path)
    need = {"model", "soil", "auc"}
    if {"model", "normal", "lighter_soil"} <= set(e4.columns):
        # T2's wide e4_summary.csv: one row per model with normal and lighter_soil AUC columns
        e4 = e4.melt(id_vars="model", value_vars=["normal", "lighter_soil"], var_name="soil", value_name="auc")
        e4["soil"] = e4["soil"].replace({"lighter_soil": "lighter"})
    if not need <= set(e4.columns):
        print(f"    !! {path.name} has columns {list(e4.columns)}; expected {sorted(need)}. E4 skipped.")
        return []
    piv = e4.pivot_table(index="model", columns="soil", values="auc", aggfunc="median")
    rows = []
    for soil in ("normal", "lighter"):
        if soil in piv.columns:
            rows.append({"metric": f"E4 AUC, {soil} soil", **{m: piv.at[m, soil] for m in piv.index}})
    if {"normal", "lighter"} <= set(piv.columns):
        drop = piv["normal"] - piv["lighter"]
        rows.append({"metric": "E4 AUC lost on lighter soil (lower is better)",
                     **{m: drop[m] for m in drop.index}, "lower_better": True})
    return rows


def decide(rows: list[dict]) -> tuple[bool, list[str]]:
    """(switch to v3?, reasons)."""
    worse = [r["metric"] for r in rows if r.get("decides") and r["v3"] < r["v2"] - TOLERANCE]
    return (not worse), worse


def fmt(v) -> str:
    return "" if v is None or (isinstance(v, float) and np.isnan(v)) else (f"{v:.1%}" if abs(v) <= 1.5 else f"{v:.2f}")


def markdown(rows: list[dict], header: str, switch: bool, worse: list[str], e4_path) -> str:
    lines = [f"# v2 vs v3 ({header})", "",
             "| Measure | NDVI | v2 model | v3 model | v3 vs v2 |", "|---|---|---|---|---|"]
    for r in rows:
        d = r["v3"] - r["v2"] if r.get("v2") is not None and r.get("v3") is not None else None
        if d is None or np.isnan(d):
            word = ""
        elif r.get("lower_better"):
            word = "better" if d < -TOLERANCE else ("worse" if d > TOLERANCE else "same")
        else:
            word = "better" if d > TOLERANCE else ("worse" if d < -TOLERANCE else "same")
        auc_row = "AUC" in r["metric"]
        f = (lambda v: "" if v is None or np.isnan(v) else f"{v:.3f}") if auc_row else fmt
        lines.append(f"| {r['metric']} | {f(r.get('ndvi'))} | {f(r.get('v2'))} | {f(r.get('v3'))} | {word} |")
    lines += ["", "E4: " + (f"from {e4_path.name}" if e4_path else "not run yet (T2: scripts/run_e4.py)"),
              "", "**App scorer:** " + ("switch experiments.kezek_scorer to model_v3."
                                       if switch else "keep model (v2). v3 is worse on: " + "; ".join(worse) + "."),
              "", "All numbers are simulation on held-out US aerial images (Agriculture-Vision), within one field."]
    return "\n".join(lines) + "\n"


def main():
    p = base_parser(__doc__)
    p.add_argument("--n-fields", type=int, default=None, help="default: config n_fields (20)")
    p.add_argument("--seed-start", type=int, default=0)
    a = p.parse_args()
    t0 = time.time()
    sets = parse_sets(a.set)
    cfg = load_config(a.config, **sets)
    n_fields = a.n_fields or cfg["n_fields"]
    seeds = range(a.seed_start, a.seed_start + n_fields)
    df, fake = load_scores_or_exit(a.scores, a.fake)
    if not has_scorer(df, "model_v3"):
        raise SystemExit("error: scores.csv has no score_model_v3 column yet. T2 adds it "
                         "(taskbook: Retrain and score). Until then run with --fake.")
    commit = commit_tag()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    name = out_name("v3_compare", commit, seeds, fake) + set_tag(sets)

    raw = yaml_top_share(a.config)
    e4_path = latest_e4(out, fake)
    rows = e2_rows(df, raw) + sim_rows(df, cfg, seeds) + e4_rows(e4_path)
    switch, worse = decide(rows)

    table = pd.DataFrame(rows)
    table["v3_minus_v2"] = table["v3"] - table["v2"]
    table.to_csv(out / f"{name}.csv", index=False)
    md = markdown(rows, stamp(commit, seeds, fake), switch, worse, e4_path)
    (out / f"{name}.md").write_text(md, encoding="utf-8")

    print("=" * 72)
    print(md)
    if fake:
        print("!! FAKE SCORES: the fake v3 model has the same strength as the fake v2 model.")
        print("   These numbers show the format only. Never put them in the deck.")
    print(f"wrote {out / (name + '.csv')}")
    print(f"      {out / (name + '.md')}")
    print(f"{time.time() - t0:.1f} s")


def yaml_top_share(path: str) -> float:
    """model.top_share from config.yaml (T2's section, not in load_config's flat dict)."""
    import yaml
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return float(((raw.get("model") or {}).get("top_share") or {}).get("value", 0.20))


if __name__ == "__main__":
    main()
