"""T2: milliseconds per image (features + model) and saved model size.

    python scripts/time_model.py --data data/av2017 [--n 1000]
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import joblib  # noqa: E402
import pandas as pd  # noqa: E402

from kezek import data as D  # noqa: E402
from kezek.features import features  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/av2017")
ap.add_argument("--n", type=int, default=1000)
a = ap.parse_args()
out = ROOT / "outputs"
meta = json.loads((out / "model_meta.json").read_text())
clf = joblib.load(out / "model.joblib")
recs = [r for r in D.discover(a.data) if r["split"] in ("val", "test")][: a.n]
t0 = time.perf_counter()
for r in recs:  # one image at a time, single process, as on a drone's companion computer
    rgb, nir, valid = D.load_bands(r)
    T = meta.get("tile_px", 512)  # time one crop, the unit a drone verifies
    rgb, nir, valid = rgb[:T, :T], nir[:T, :T], valid[:T, :T]
    if valid.mean() < 0.01:
        continue
    X = pd.DataFrame([features(rgb, nir, valid)])[meta["features"]]
    clf.predict_proba(X)
ms = (time.perf_counter() - t0) * 1000 / max(len(recs), 1)
size_kb = (out / "model.joblib").stat().st_size / 1024
msg = f"{len(recs)} images: {ms:.1f} ms per image (read + features + model), model file {size_kb:.0f} KB"
print(msg)
(out / "timing.txt").write_text(msg + "\n")
