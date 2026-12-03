"""T2: print what a download actually contains, before trusting any code.

    python scripts/inspect_data.py data/av2017
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image  # noqa: E402

from kezek import data as D  # noqa: E402

root = Path(sys.argv[1] if len(sys.argv) > 1 else "data/av2017")
dirs = Counter()
for p in root.rglob("*"):
    if p.is_file():
        dirs[str(p.parent.relative_to(root))] += 1
print("Folders (file count):")
for d, n in sorted(dirs.items())[:60]:
    print(f"  {n:7d}  {d}")
recs = D.discover(root)
print(f"\nImages with RGB: {len(recs)}")
print("By split:", dict(Counter(r["split"] for r in recs)))
print("Fields by split:", {s: len({r['field_id'] for r in recs if r['split'] == s})
                           for s in set(r["split"] for r in recs)})
cls = Counter(c for r in recs for c in r["labels"])
print("Label files per class:", dict(cls))
print("Have NIR:", sum("nir" in r for r in recs), " boundary:", sum("boundary" in r for r in recs),
      " mask:", sum("mask" in r for r in recs))
if recs:
    r = recs[0]
    im = Image.open(r["rgb"])
    print(f"Example: {r['image_id']}  field {r['field_id']}  rgb {im.size} {im.mode}")
    for k in ("nir", "boundary", "mask"):
        if k in r:
            j = Image.open(r[k])
            print(f"  {k}: {j.size} {j.mode}")
