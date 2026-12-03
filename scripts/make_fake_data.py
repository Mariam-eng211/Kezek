"""Make a small fake dataset in the Agriculture-Vision layout, to test the pipeline
without the real download. Two layouts:
  challenge: <split>/images/{rgb,nir}, <split>/labels/<class>, boundaries, masks; test has no labels
  paper:     flat folders + data2017_splits.json, field-scale images that need tiling
    python scripts/make_fake_data.py data/fake_challenge challenge
"""
import json
import string
import sys
from pathlib import Path

import numpy as np
from PIL import Image

out, kind = Path(sys.argv[1]), (sys.argv[2] if len(sys.argv) > 2 else "challenge")
rng = np.random.default_rng(1)
S = 512
CLASSES = ["drydown", "weed_cluster", "nutrient_deficiency", "double_plant"]


def fid():
    return "".join(rng.choice(list(string.ascii_uppercase + string.digits), 9))


def make(h, w):
    """Field image with a field-level brightness offset and random stress patches."""
    base_n = rng.uniform(0.55, 0.8)
    nir = np.clip(base_n + rng.normal(0, 0.05, (h, w)), 0, 1)
    red = np.clip(0.2 + rng.normal(0, 0.04, (h, w)), 0, 1)
    green = np.clip(0.35 + rng.normal(0, 0.04, (h, w)), 0, 1)
    labels = {c: np.zeros((h, w), bool) for c in CLASSES}
    for _ in range(int(rng.integers(0, 4 * (h * w) // (S * S) + 1))):
        c = CLASSES[int(rng.integers(len(CLASSES)))]
        y, x = int(rng.integers(0, h - 100)), int(rng.integers(0, w - 100))
        hh, ww = int(rng.integers(60, 200)), int(rng.integers(60, 200))
        sl = (slice(y, y + hh), slice(x, x + ww))
        labels[c][sl] = True
        if c == "drydown":
            nir[sl] -= 0.25; red[sl] += 0.1
        elif c == "weed_cluster":  # texture, not mean NDVI
            green[sl] += rng.normal(0, 0.15, (min(hh, h - y), min(ww, w - x)))
        elif c == "nutrient_deficiency":
            green[sl] += 0.08; nir[sl] -= 0.08
    to8 = lambda a: (np.clip(a, 0, 1) * 255).astype(np.uint8)  # noqa: E731
    rgb = np.stack([to8(red), to8(green), to8(red * 0.8)], -1)
    bound = np.full((h, w), 255, np.uint8); bound[:, : w // 20] = 0
    return rgb, to8(nir), bound, labels


def save(d, iid, rgb, nir, bound, labels, with_labels=True):
    for sub, arr in (("images/rgb", rgb), ("images/nir", nir)):
        (d / sub).mkdir(parents=True, exist_ok=True)
        Image.fromarray(arr).save(d / sub / f"{iid}.jpg", quality=92)
    for sub, arr in (("boundaries", bound), ("masks", np.full(bound.shape, 255, np.uint8))):
        (d / sub).mkdir(parents=True, exist_ok=True)
        Image.fromarray(arr).save(d / sub / f"{iid}.png")
    if with_labels:
        for c, m in labels.items():
            (d / "labels" / c).mkdir(parents=True, exist_ok=True)
            Image.fromarray((m * 255).astype(np.uint8)).save(d / "labels" / c / f"{iid}.png")


if kind == "challenge":
    for split, nf in (("train", 40), ("val", 16), ("test", 6)):
        for _ in range(nf):
            f = fid()
            for k in range(6):
                rgb, nir, b, lab = make(S, S)
                save(out / split, f"{f}_{k*S}-0-{(k+1)*S}-{S}", rgb, nir, b, lab, split != "test")
else:  # paper: field-scale images, split by JSON
    splits = {"train": [], "val": [], "test": []}
    for split, nf in (("train", 20), ("val", 8), ("test", 8)):
        for _ in range(nf):
            f = fid(); splits[split].append(f)
            rgb, nir, b, lab = make(3 * S, 2 * S + 100)
            save(out, f, rgb, nir, b, lab)
    (out / "data2017_splits.json").write_text(json.dumps(splits))
print("fake data in", out)
