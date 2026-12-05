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


def test_v3_compare_needs_the_v3_column(tmp_path):
    from kezek.fields import fake_scores
    p = tmp_path / "scores.csv"
    fake_scores().drop(columns=["score_model_v3"]).to_csv(p, index=False)
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_v3_compare.py"), "--scores", str(p),
                        "--out", str(tmp_path)], capture_output=True, text=True, cwd=ROOT, timeout=120)
    assert r.returncode != 0 and "score_model_v3" in r.stderr
