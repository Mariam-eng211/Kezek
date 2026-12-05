"""The v3 comparison script runs end to end on fake scores (T1)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v3_compare_runs_on_fake_scores(tmp_path):
    (tmp_path / "e4_test_FAKE.csv").write_text(
        "model,soil,auc\nv2,normal,0.84\nv2,lighter,0.70\nv3,normal,0.83\nv3,lighter,0.81\n")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_v3_compare.py"), "--fake",
                        "--n-fields", "2", "--out", str(tmp_path)],
                       capture_output=True, text=True, cwd=ROOT, timeout=300)
    assert r.returncode == 0, r.stderr
    md = next(tmp_path.glob("v3_compare_*_FAKE.md")).read_text()
    assert "E1 stressed verified" in md and "E3 Link loss, hybrid" in md
    assert "E4 AUC lost on lighter soil" in md and "App scorer" in md
    assert "FAKE" in r.stdout


def test_e4_reads_t2_wide_summary(tmp_path):
    """T2 hands over e4_summary.csv in wide form (normal, lighter_soil columns); both forms work."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_v3_compare as V
    p = tmp_path / "e4_summary.csv"
    p.write_text("model,lighter_soil,normal,auc_drop,pass_mark,verdict\n"
                 "v2,0.726,0.838,0.112,x,PASS\nv3,0.839,0.841,0.003,x,PASS\nndvi,0.425,0.428,0.004,x,PASS\n")
    rows = {r["metric"]: r for r in V.e4_rows(p)}
    drop = rows["E4 AUC lost on lighter soil (lower is better)"]
    assert abs(drop["v2"] - 0.112) < 1e-9 and abs(drop["v3"] - 0.002) < 1e-9
    assert abs(rows["E4 AUC, lighter soil"]["ndvi"] - 0.425) < 1e-9


def test_v3_compare_needs_the_v3_column(tmp_path):
    from kezek.fields import fake_scores
    p = tmp_path / "scores.csv"
    fake_scores().drop(columns=["score_model_v3"]).to_csv(p, index=False)
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_v3_compare.py"), "--scores", str(p),
                        "--out", str(tmp_path)], capture_output=True, text=True, cwd=ROOT, timeout=120)
    assert r.returncode != 0 and "score_model_v3" in r.stderr
