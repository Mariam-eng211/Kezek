"""T2 E4: the lighter-soil test.

On the held-out test crops, soil pixels only (NDVI below 0.2, inside the valid area) are
brightened x1.3 on RGB and NIR, clipped to the valid range. Both models (v2 and v3, as
trained by make_scores.py, NOT retrained) and the NDVI baseline score the normal and the
lighter-soil crops. Pass mark: v3 loses much less AUC than v2 (config t2.e4_pass_ratio).

    python scripts/run_e4.py --data data/av2017            # both stages
    python scripts/run_e4.py --data data/av2017 --stage features   # images only, no sklearn
    python scripts/run_e4.py --stage score                         # needs scikit-learn

Writes outputs/e4_features_light.csv.gz, outputs/e4_results.csv, outputs/e4_summary.csv
and docs/E4_REPORT.md (text only, no images).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from kezek import data as D  # noqa: E402
from kezek.build import load_cfg  # noqa: E402
from kezek.features import features, lighten_soil  # noqa: E402

OUT = ROOT / "outputs"
DOCS = ROOT / "docs"


def _light(args):
    rec, box, iid, factor = args
    rgb, nir, valid = D.load_bands(rec)
    x1, y1, x2, y2 = map(int, box.split(","))
    rgb, nir, v = rgb[y1:y2, x1:x2], nir[y1:y2, x1:x2], valid[y1:y2, x1:x2]
    r, n = rgb[..., 0], nir
    soil_share = float((v & ((n - r) / (n + r + 1e-6) < 0.2)).sum() / max(int(v.sum()), 1))
    rgb2, nir2 = lighten_soil(rgb, nir, v, factor)
    return {"image_id": iid, "soil_share": soil_share, **features(rgb2, nir2, v)}


def test_rows(cfg):
    df = pd.read_csv(OUT / "table.csv.gz")
    df, _ = D.assign_splits(df, seed=cfg["split_seed"])
    return df[df["split"] == "test"].reset_index(drop=True)


def stage_features(data_dir, cfg, jobs=None):
    te = test_rows(cfg)
    factor = float(cfg.get("e4_soil_factor", 1.3))
    recs = {r["image_id"]: r for r in D.discover(data_dir)}
    print(f"E4: lightening soil x{factor} on {len(te)} test crops ({te['field_id'].nunique()} fields)")
    args = [(recs[s], b, i, factor) for s, b, i in zip(te["src_image"], te["box"], te["image_id"])]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count()) as ex:
        rows = list(ex.map(_light, args, chunksize=16))
    pd.DataFrame(rows).to_csv(OUT / "e4_features_light.csv", index=False)
    print("Wrote outputs/e4_features_light.csv")


def stage_score(cfg):
    import joblib
    from kezek import model as M

    te = test_rows(cfg)
    light = pd.read_csv(OUT / "e4_features_light.csv")
    keep = ["image_id", "field_id", "split", "label"]
    light = te[keep].merge(light, on="image_id")
    meta = json.loads((OUT / "model_meta.json").read_text())
    ndvi_name = meta.get("ndvi_variant", "field_dev")
    clf2, clf3 = joblib.load(OUT / "model.joblib"), joblib.load(OUT / "model_v3.joblib")

    rows = []
    sets = {"normal": M.add_relative(te), "lighter_soil": M.add_relative(light)}
    for soil, d in sets.items():
        scores = {"ndvi": M.ndvi_variants(d)[ndvi_name],
                  "v2": clf2.predict_proba(d[M.FEATURES_V2])[:, 1],
                  "v3": clf3.predict_proba(d[M.FEATURES_V3])[:, 1]}
        for name, s in scores.items():
            rows.append({"model": name, "soil": soil, "auc": M.auc(d["label"], s),
                         "precision_top20": M.top_precision(d["label"], s),
                         "recall_top20": M.top_recall(d["label"], s), "n": len(d)})
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "e4_results.csv", index=False)

    w = res.pivot(index="model", columns="soil", values="auc")
    w["auc_drop"] = w["normal"] - w["lighter_soil"]
    w = w.reindex(["v2", "v3", "ndvi"]).reset_index()
    ratio = float(cfg.get("e4_pass_ratio", 0.5))
    d2, d3 = float(w.loc[0, "auc_drop"]), float(w.loc[1, "auc_drop"])
    if d2 < 0.01:
        verdict = (f"INCONCLUSIVE: lighter soil barely hurt v2 (drop {d2:+.3f}), "
                   "so this test does not separate the models.")
    elif d3 <= ratio * d2:
        verdict = (f"PASS: v3 lost {d3:+.3f} AUC vs v2 {d2:+.3f} "
                   f"(pass mark: v3 drop at most {ratio:.0%} of v2's).")
    else:
        verdict = (f"FAIL: v3 lost {d3:+.3f} AUC vs v2 {d2:+.3f} "
                   f"(pass mark: v3 drop at most {ratio:.0%} of v2's). "
                   "Plan answer: retrain on 100 Kyrgyz plots.")
    w["pass_mark"] = f"v3 drop <= {ratio:.0%} of v2 drop"
    w["verdict"] = verdict.split(":")[0]
    w.to_csv(OUT / "e4_summary.csv", index=False)

    soil = light["soil_share"]
    DOCS.mkdir(exist_ok=True)
    lines = [
        "# E4: the lighter-soil test", "",
        "Numbers are copied by `scripts/run_e4.py` from `outputs/e4_results.csv` and "
        "`outputs/e4_summary.csv`. Rerun the script to refresh them.", "",
        "## What was done",
        f"- Held-out **test** crops: {len(te)} crops from {te['field_id'].nunique()} fields "
        f"(US, Agriculture-Vision 2017), {te['label'].mean():.1%} stressed.",
        f"- Soil pixels only (NDVI below 0.2, inside the field boundary and valid mask) were "
        f"brightened x{cfg.get('e4_soil_factor', 1.3)} on red, green, blue and NIR, then clipped "
        "to the valid range. Plant pixels were not changed.",
        f"- Soil covered a median {soil.median():.0%} of each crop "
        f"(middle half {soil.quantile(.25):.0%} to {soil.quantile(.75):.0%}).",
        "- The models were **not retrained**: v2 and v3 as trained by `make_scores.py` "
        "score the changed crops. Field-relative features use the medians of the changed "
        "crops, as they would on a lighter-soil field.",
        "- This is a **simulated** soil change on US images, not a test on Kyrgyz fields.", "",
        "## Result (test AUC)", "",
        "| Scorer | Normal soil | Lighter soil | AUC drop |", "|---|---|---|---|"]
    names = {"v2": "Model v2 (15 features)", "v3": "Model v3 (soil-robust)",
             "ndvi": f"NDVI baseline ({ndvi_name})"}
    for r in w.itertuples():
        lines.append(f"| {names[r.model]} | {r.normal:.3f} | {r.lighter_soil:.3f} | "
                     f"{r.auc_drop:+.3f} |")
    p = res.pivot(index="model", columns="soil", values="precision_top20")
    lines += ["", "Precision in the top 20%: " + ", ".join(
        f"{m} {p.loc[m, 'normal']:.1%} -> {p.loc[m, 'lighter_soil']:.1%}" for m in ("v2", "v3")),
        "", f"## Verdict", "", f"**{verdict}**", "",
        "Pass mark (assumption, `config.yaml` t2.e4_pass_ratio): v3 must lose at most "
        f"{ratio:.0%} as much AUC as v2.", "",
        "## What it means",
        "- Read a pass with care: the change is one uniform brightness factor, and v3's raw "
        "plant-only and NDVI features are unchanged by exactly that kind of change by design "
        "(plant pixels are not touched; NDVI is a ratio). So a pass shows v3 is built the way "
        "we intended; real soil also differs in colour, texture and moisture, which this test "
        "does not simulate.",
        "- A pass shows the v3 features depend less on soil brightness. It does not show "
        "the model works on Kyrgyz beet: the domain gap (US fields, other crops, other "
        "cameras) remains, and the plan still needs about 100 labelled Kyrgyz plots.",
        "- A fail means soil still leaks into the score, and the answer is to retrain on "
        "100 Kyrgyz plots.", ""]
    (DOCS / "E4_REPORT.md").write_text("\n".join(lines))
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/av2017")
    ap.add_argument("--stage", choices=["all", "features", "score"], default="all")
    ap.add_argument("--jobs", type=int, default=None)
    a = ap.parse_args()
    cfg = load_cfg()
    if a.stage in ("all", "features"):
        stage_features(a.data, cfg, a.jobs)
    if a.stage in ("all", "score"):
        stage_score(cfg)


if __name__ == "__main__":
    main()
