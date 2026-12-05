"""T2 main script: features -> labels -> split -> NDVI baseline -> model -> E2 -> scores.csv.

    python scripts/make_scores.py --data data/av2017

Writes (all in outputs/, which is git-ignored):
  table.csv.gz           features + labels (from python -m kezek.build; --rebuild to redo)
  scores.csv             image_id, field_id, split, label, score_ndvi, score_model,
                         score_model_v3 (+ satellite_flag after make_satellite.py)  (contract)
  v2_v3_compare.csv      AUC, top-20% recall and precision: NDVI, v2, v3 (test)
  thumbs/<image_id>.png  128 px thumbnail of every test image (contract)
  e2_<commit>.csv        AUC and top-20% recall, NDVI vs model, on test (contract)
  e2_report_<commit>.md  everything for the model card and the standup
  model.joblib           the trained model;  model_meta.json  its settings
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from PIL import Image  # noqa: E402

from kezek import data as D  # noqa: E402
from kezek import model as M  # noqa: E402

OUT = ROOT / "outputs"

from kezek.build import DEFAULT_CFG, build_table, load_cfg  # noqa: E402


def commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                       stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return "nogit"


def save_thumbs(test: pd.DataFrame, rgb_of: dict, size=128):
    tdir = OUT / "thumbs"
    tdir.mkdir(parents=True, exist_ok=True)
    for src, grp in test.groupby("src_image"):
        im = Image.open(rgb_of[src]).convert("RGB")
        for _, row in grp.iterrows():
            x1, y1, x2, y2 = map(int, row["box"].split(","))
            crop = im if (x1, y1) == (0, 0) and (x2, y2) == im.size else im.crop((x1, y1, x2, y2))
            crop.resize((size, size), Image.BILINEAR).save(tdir / f"{row['image_id']}.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/av2017")
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--jobs", type=int, default=-1)
    ap.add_argument("--no-thumbs", action="store_true")
    a = ap.parse_args()
    cfg = load_cfg()
    OUT.mkdir(exist_ok=True)
    cache, meta_p = OUT / "table.csv.gz", OUT / "table_meta.json"
    if cache.exists() and meta_p.exists() and not a.rebuild:
        df, tmeta = pd.read_csv(cache), json.loads(meta_p.read_text())
        print(f"Loaded features table ({len(df)} rows). Use --rebuild to re-read images.")
    else:
        df, _, tmeta = build_table(a.data, cfg, None if a.jobs < 0 else a.jobs)
        df.to_csv(cache, index=False)
        meta_p.write_text(json.dumps(tmeta, indent=2))
    targets, classes = tmeta["targets"], tmeta["classes"]
    a.data = tmeta.get("data", a.data)

    missing = [c for c in M.V3_RAW if c not in df.columns]
    if missing:
        sys.exit(f"The features table has no v3 columns ({missing[:3]}...). It was built "
                 "with the v2 code: rerun with --rebuild (or python -m kezek.build).")
    df, split_how = D.assign_splits(df, seed=cfg["split_seed"])
    df = M.add_relative(df)  # v3 field-relative features (per field, label-free)
    rep = [f"# E2 report (commit {commit()})", "", f"- Data: `{a.data}`",
           f"- Classes on disk: {', '.join(classes)}",
           f"- Label: 1 if any of {', '.join(targets)} covers >= "
           f"{cfg['label_min_share']:.0%} of the valid area (assumption)",
           f"- Split: {split_how}. Field overlap check passed.", ""]
    rep += ["| Set | Images | Fields | Stressed share |", "|---|---|---|---|"]
    for s in ("train", "val", "test"):
        d = df[df["split"] == s]
        rep.append(f"| {s} | {len(d)} | {d['field_id'].nunique()} | {d['label'].mean():.1%} |")
    tr, va, te = (df[df["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
    if min(len(tr), len(va), len(te)) == 0 or tr["label"].nunique() < 2:
        sys.exit("A split is empty or train has one class. See the table above:\n" + "\n".join(rep))

    # ---- NDVI baseline, chosen on validation only
    ndvi_name, ndvi_val_aucs = M.pick_ndvi(va)
    rep += ["", "## Validation (used for every choice)", "",
            "NDVI variants, validation AUC: " +
            ", ".join(f"{k} {v:.3f}" for k, v in ndvi_val_aucs.items()) + f" -> **{ndvi_name}**"]

    # ---- Model: tune on validation, then seed spread
    best, grid = M.tune(tr, va)
    spread = M.seed_spread(tr, va, best)
    clf = M.fit(tr[M.FEATURES], tr["label"], **best)
    s_val_model = clf.predict_proba(va[M.FEATURES])[:, 1]
    s_val_ndvi = M.ndvi_variants(va)[ndvi_name]
    val_model_auc, val_ndvi_auc = M.auc(va["label"], s_val_model), ndvi_val_aucs[ndvi_name]
    gap, spr = val_model_auc - val_ndvi_auc, max(spread) - min(spread)
    lo, hi = M.field_bootstrap_diff(va, s_val_model, s_val_ndvi)
    kill = gap <= spr
    rep += [f"Best settings: {best}",
            f"Validation AUC: model {val_model_auc:.3f}, NDVI {val_ndvi_auc:.3f}, gap {gap:+.3f}",
            f"5-seed model AUCs: {', '.join(f'{x:.3f}' for x in spread)} (spread {spr:.3f})",
            f"Field-bootstrap 90% interval of the gap: {lo:+.3f} to {hi:+.3f}",
            f"**Kill criterion (gap must exceed the seed spread): "
            f"{'FAILED - stop model work, tell the team' if kill else 'passed'}**"]

    # ---- Test: touched once
    s_te_model = clf.predict_proba(te[M.FEATURES])[:, 1]
    s_te_ndvi = M.ndvi_variants(te)[ndvi_name]
    e2 = pd.DataFrame([
        {"scorer": f"NDVI ({ndvi_name})", "auc": M.auc(te["label"], s_te_ndvi),
         "recall_top20": M.top_recall(te["label"], s_te_ndvi),
         "precision_top20": M.top_precision(te["label"], s_te_ndvi)},
        {"scorer": "Model (HistGradientBoosting)", "auc": M.auc(te["label"], s_te_model),
         "recall_top20": M.top_recall(te["label"], s_te_model),
         "precision_top20": M.top_precision(te["label"], s_te_model)},
    ])
    # ---- v3: same split, same seed, same HistGradientBoosting settings as v2 (`best`)
    clf3 = M.fit(tr[M.FEATURES_V3], tr["label"], **best)
    s_val_v3 = clf3.predict_proba(va[M.FEATURES_V3])[:, 1]
    s_te_v3 = clf3.predict_proba(te[M.FEATURES_V3])[:, 1]
    spread3 = M.seed_spread(tr, va, best, features=M.FEATURES_V3)
    val_v3_auc = M.auc(va["label"], s_val_v3)
    e2 = pd.concat([e2, pd.DataFrame([
        {"scorer": "Model v3 (soil-robust features)", "auc": M.auc(te["label"], s_te_v3),
         "recall_top20": M.top_recall(te["label"], s_te_v3),
         "precision_top20": M.top_precision(te["label"], s_te_v3)}])], ignore_index=True)
    e2["n_test_images"], e2["n_test_fields"] = len(te), te["field_id"].nunique()
    e2["stressed_share"] = te["label"].mean()
    e2["max_possible_recall_top20"] = min(1.0, 0.2 / te["label"].mean())
    c = commit()
    e2.to_csv(OUT / f"e2_{c}.csv", index=False)
    tlo, thi = M.field_bootstrap_diff(te, s_te_model, s_te_ndvi)
    alarms = []
    if e2.loc[1, "auc"] > 0.95:
        alarms.append("test AUC above 0.95")
    if e2.loc[1, "auc"] - val_model_auc > 0.05:
        alarms.append("test far better than validation")
    rep += ["", "## Test (held-out fields, touched once)", "",
            "| Scorer | AUC | Recall in top 20% | Precision in top 20% |", "|---|---|---|---|"]
    rep += [f"| {r.scorer} | {r.auc:.3f} | {r.recall_top20:.1%} | {r.precision_top20:.1%} |"
            for r in e2.itertuples()]
    rep += ["", f"Stressed share on test is {te['label'].mean():.1%}, so recall in the top 20% "
            f"cannot exceed {e2.loc[0, 'max_possible_recall_top20']:.1%}; "
            f"random ordering would give 20.0% recall and {te['label'].mean():.1%} precision."]
    rep += ["", f"Test AUC gap, field-bootstrap 90% interval: {tlo:+.3f} to {thi:+.3f}",
            f"Leakage alarms: {', '.join(alarms) if alarms else 'none'}"]

    # ---- v2 vs v3 vs NDVI (the v3 handoff table)
    e2["model"] = ["ndvi", "v2", "v3"]
    e2.loc[e2["model"] == "v2", "val_auc"] = val_model_auc
    e2.loc[e2["model"] == "v3", "val_auc"] = val_v3_auc
    e2.loc[e2["model"] == "ndvi", "val_auc"] = val_ndvi_auc
    e2.loc[e2["model"] == "v2", "val_seed_spread"] = spr
    e2.loc[e2["model"] == "v3", "val_seed_spread"] = max(spread3) - min(spread3)
    e2.loc[e2["model"] == "v2", "n_features"] = len(M.FEATURES_V2)
    e2.loc[e2["model"] == "v3", "n_features"] = len(M.FEATURES_V3)
    e2.to_csv(OUT / "v2_v3_compare.csv", index=False)
    lo3, hi3 = M.field_bootstrap_diff(te, s_te_v3, s_te_model)
    rep += ["", "## v2 vs v3 (same split, seed and settings; v3 = field-relative, plant-only, SAVI)",
            "", f"- Features: v2 {len(M.FEATURES_V2)}, v3 {len(M.FEATURES_V3)}",
            f"- Validation AUC: v2 {val_model_auc:.3f}, v3 {val_v3_auc:.3f}",
            f"- v3 5-seed validation AUCs: {', '.join(f'{x:.3f}' for x in spread3)} "
            f"(spread {max(spread3) - min(spread3):.3f})",
            f"- Test AUC: v2 {e2.loc[1, 'auc']:.3f}, v3 {e2.loc[2, 'auc']:.3f}; "
            f"v3 minus v2, field-bootstrap 90% interval: {lo3:+.3f} to {hi3:+.3f}",
            f"- Test precision in top 20%: v2 {e2.loc[1, 'precision_top20']:.1%}, "
            f"v3 {e2.loc[2, 'precision_top20']:.1%}",
            "- Normal-soil accuracy is only half the story: E4 (scripts/run_e4.py) tests "
            "lighter soil."]

    # ---- scores.csv (contract) for val + test rows
    vt = pd.concat([va.assign(_m=s_val_model, _n=s_val_ndvi, _m3=s_val_v3),
                    te.assign(_m=s_te_model, _n=s_te_ndvi, _m3=s_te_v3)], ignore_index=True)
    vt["score_model"] = M.to_unit(vt["_m"]).round(5)
    vt["score_ndvi"] = M.to_unit(vt["_n"]).round(5)
    vt["score_model_v3"] = M.to_unit(vt["_m3"]).round(5)
    cols = ["image_id", "field_id", "split", "label", "score_ndvi", "score_model",
            "score_model_v3"]
    sat = OUT / "satellite_flags.csv"  # from scripts/make_satellite.py, if it has been run
    if sat.exists():
        vt = vt.merge(pd.read_csv(sat)[["image_id", "satellite_flag"]], on="image_id",
                      how="left")
        vt["satellite_flag"] = vt["satellite_flag"].fillna(0).astype(int)
        cols.append("satellite_flag")
    vt[cols].to_csv(OUT / "scores.csv", index=False)
    detail = ["image_id", "src_image", "box", "valid_share"] + \
        [x for x in vt.columns if x.startswith("share_")]
    vt.assign(prob_model=vt["_m"]).loc[:, detail + ["prob_model"]] \
        .to_csv(OUT / "scores_detail.csv", index=False)

    joblib.dump(clf, OUT / "model.joblib")
    joblib.dump(clf3, OUT / "model_v3.joblib")
    (OUT / "model_meta.json").write_text(json.dumps(
        {"features": M.FEATURES, "features_v3": M.FEATURES_V3, "params": best, "ndvi_variant": ndvi_name,
         "targets": targets, "commit": c, **{k: cfg[k] for k in DEFAULT_CFG}}, indent=2))
    thumbs_done = (OUT / "thumbs").exists() and \
        all((OUT / "thumbs" / f"{i}.png").exists() for i in te["image_id"])
    if thumbs_done:
        rep.append(f"\nThumbnails: all {len(te)} test images present in outputs/thumbs/")
    elif not a.no_thumbs and Path(a.data).exists():
        rgb_of = {r["image_id"]: r["rgb"] for r in D.discover(a.data)}
        save_thumbs(te, rgb_of)
        rep.append(f"\nThumbnails: {len(te)} written to outputs/thumbs/")
    rep += ["", "Scores in scores.csv are rank-scaled to 0-1 over val+test (higher = check "
            "first), for both scorers, so T1's distance trade-off treats them alike."]
    (OUT / f"e2_report_{c}.md").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))


if __name__ == "__main__":
    main()
