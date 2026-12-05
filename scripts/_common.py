"""Shared helpers for T1 scripts: repo path, commit tag, argument parsing."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def commit_tag() -> str:
    """Short commit hash, '-dirty' if there are uncommitted changes, 'nogit' outside git."""
    try:
        h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                           capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT,
                               capture_output=True, text=True, check=True).stdout.strip()
        return h + ("-dirty" if dirty else "")
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "nogit"


def base_parser(description: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--scores", default=str(ROOT / "outputs" / "scores.csv"),
                   help="T2's scores.csv (default: outputs/scores.csv)")
    p.add_argument("--fake", action="store_true",
                   help="use synthetic scores (until T2's file exists). Outputs are marked FAKE.")
    p.add_argument("--config", default=str(ROOT / "config.yaml"))
    p.add_argument("--out", default=str(ROOT / "outputs"))
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                   help="override a config value for this run, e.g. --set verify_ticks=5. "
                        "Output names get a _set-... tag so they never replace the headline run.")
    return p


def parse_sets(items: list[str]) -> dict:
    """['verify_ticks=5', 'event_at_share=0.6'] -> {'verify_ticks': 5, 'event_at_share': 0.6}"""
    out = {}
    for item in items:
        key, _, val = item.partition("=")
        if not _:
            raise SystemExit(f"error: --set needs KEY=VALUE, got {item!r}")
        try:
            out[key] = int(val)
        except ValueError:
            try:
                out[key] = float(val)
            except ValueError:
                out[key] = val
    return out


def set_tag(overrides: dict) -> str:
    return "".join(f"_set-{k}={v}" for k, v in overrides.items())


def out_name(prefix: str, commit: str, seeds: range, fake: bool) -> str:
    tag = f"{prefix}_{commit}_seeds{seeds.start}-{seeds.stop - 1}"
    return tag + ("_FAKE" if fake else "")


def stamp(commit: str, seeds: range, fake: bool) -> str:
    s = f"commit {commit} · seeds {seeds.start}-{seeds.stop - 1}"
    return s + (" · FAKE SCORES, NOT FOR THE DECK" if fake else "")


def load_scores_or_exit(path: str, fake: bool):
    """get_scores, but a missing file prints one plain line instead of a traceback."""
    from kezek.fields import get_scores
    try:
        return get_scores(path, fake)
    except (FileNotFoundError, ValueError) as e:
        raise SystemExit(f"error: {e}")


def check_scorer(df, cfg: dict) -> None:
    """Exit with one plain line if config asks for a scorer scores.csv does not have yet."""
    from kezek.fields import has_scorer
    name = cfg.get("kezek_scorer", "model")
    if not has_scorer(df, name):
        raise SystemExit(f"error: kezek_scorer is {name!r} but scores.csv has no column for it. "
                         "For model_v3, T2 adds score_model_v3 (taskbook: Retrain and score).")
