"""T2: simulated satellite screen, SIMULATED FROM AERIAL IMAGES (not real satellite data).

Each crop's NDVI is averaged into ~10 m pixels (the Sentinel-2 grid). All 10 m pixels of
one field are pooled, and the field-relative bottom 15% are flagged. A crop gets
satellite_flag = 1 when at least `satellite_crop_min_share` of its 10 m pixels are flagged.

    python scripts/make_satellite.py --data data/av2017

Needs only numpy, pandas, Pillow, PyYAML. Reads outputs/table.csv.gz (from kezek.build).
Writes outputs/satellite_flags.csv (image_id, sat_flag_share, satellite_flag) and
outputs/satellite_screen.csv (screen recall on val and test). If outputs/scores.csv
exists, its satellite_flag column is added or refreshed.
"""
from __future__ import annotations

import argparse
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

OUT = ROOT / "outputs"
LABEL = "simulated from aerial images"


def coarse_ndvi(rgb, nir, valid, block):
    """Mean NDVI per block x block pixel cell; NaN where under half the cell is valid."""
    r = rgb[..., 0]
    ndvi = (nir - r) / (nir + r + 1e-6)
    h, w = (valid.shape[0] // block) * block, (valid.shape[1] // block) * block
    if h == 0 or w == 0:  # crop smaller than one 10 m pixel: one cell
        ok = valid.mean() >= 0.5
        return np.array([[ndvi[valid].mean() if ok else np.nan]])
    nd = np.where(valid, ndvi, 0.0)[:h, :w].reshape(h // block, block, w // block, block)
    vv = valid[:h, :w].reshape(h // block, block, w // block, block)
    cnt = vv.sum(axis=(1, 3))
    mean = nd.sum(axis=(1, 3)) / np.maximum(cnt, 1)
    return np.where(cnt >= 0.5 * block * block, mean, np.nan)


def _work(args):
    rec, box, iid, block = args
    rgb, nir, valid = D.load_bands(rec)
    x1, y1, x2, y2 = map(int, box.split(","))
    c = coarse_ndvi(rgb[y1:y2, x1:x2], nir[y1:y2, x1:x2], valid[y1:y2, x1:x2], block)
    return iid, c.ravel()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/av2017")
    ap.add_argument("--jobs", type=int, default=None)
    a = ap.parse_args()
    cfg = load_cfg()
    pix_m = float(cfg.get("satellite_pixel_m", 10))
    gsd_m = float(cfg.get("image_gsd_m", 0.1))
    share = float(cfg.get("satellite_flag_share", 0.15))
    min_crop = float(cfg.get("satellite_crop_min_share", 0.25))
    block = max(1, int(round(pix_m / gsd_m)))

    df = pd.read_csv(OUT / "table.csv.gz")
    df, _ = D.assign_splits(df, seed=cfg["split_seed"])
    df = df[df["split"].isin(["val", "test"])].reset_index(drop=True)
    recs = {r["image_id"]: r for r in D.discover(a.data)}
    print(f"{len(df)} val+test crops; 10 m pixel = {block} x {block} image pixels "
          f"({gsd_m * 100:.0f} cm/pixel assumed)")
    jobs = [(recs[s], b, i, block) for s, b, i in zip(df["src_image"], df["box"], df["image_id"])]
    with ProcessPoolExecutor(max_workers=a.jobs or os.cpu_count()) as ex:
        cells = dict(ex.map(_work, jobs, chunksize=16))

    # Field-relative bottom `share` of 10 m pixels, pooled over every crop of the field
    rows = []
    for fid, grp in df.groupby("field_id"):
        allc = np.concatenate([cells[i] for i in grp["image_id"]])
        allc = allc[~np.isnan(allc)]
        thr = np.percentile(allc, share * 100) if len(allc) else np.nan
        for iid in grp["image_id"]:
            c = cells[iid][~np.isnan(cells[iid])]
            s = float((c <= thr).mean()) if len(c) else 0.0
            rows.append({"image_id": iid, "sat_cells": len(c), "sat_flag_share": round(s, 4)})
    fl = pd.DataFrame(rows)
    fl["satellite_flag"] = (fl["sat_flag_share"] >= min_crop).astype(int)
    fl["note"] = LABEL
    fl.to_csv(OUT / "satellite_flags.csv", index=False)

    m = df.merge(fl, on="image_id")
    res = []
    for sp in ("val", "test"):
        d = m[m["split"] == sp]
        pos = d["label"] == 1
        flagged = d["satellite_flag"] == 1
        recall = float((flagged & pos).sum() / max(int(pos.sum()), 1))
        fshare = float(flagged.mean())
        res.append({"split": sp, "crops": len(d), "fields": d["field_id"].nunique(),
                    "stressed_share": float(pos.mean()), "flagged_share": fshare,
                    "screen_recall": recall,
                    "screen_precision": float(d.loc[flagged, "label"].mean()) if flagged.any()
                    else float("nan"),
                    "lift_vs_random": recall / fshare if fshare else float("nan"),
                    "pixel_m": pix_m, "flag_share": share, "crop_min_share": min_crop,
                    "note": LABEL})
    res = pd.DataFrame(res)
    res.to_csv(OUT / "satellite_screen.csv", index=False)

    sc = OUT / "scores.csv"
    if sc.exists():
        s = pd.read_csv(sc).drop(columns=["satellite_flag"], errors="ignore")
        s = s.merge(fl[["image_id", "satellite_flag"]], on="image_id", how="left")
        s["satellite_flag"] = s["satellite_flag"].fillna(0).astype(int)
        s.to_csv(sc, index=False)
        print("Added satellite_flag to outputs/scores.csv")
    print(f"Satellite screen ({LABEL}):")
    print(res[["split", "crops", "stressed_share", "flagged_share", "screen_recall",
               "screen_precision", "lift_vs_random"]].to_string(index=False))


if __name__ == "__main__":
    main()
