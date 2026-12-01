"""Write outputs/scores_FAKE.csv in the exact scores.csv format, so T1 and T3 can build
and test before T2's real file exists (Wed 17:00).

    python scripts/make_fake_scores.py
    python scripts/run_e1.py --scores outputs/scores_FAKE.csv

Never use anything made from this file in the deck.
"""
from __future__ import annotations

from pathlib import Path

from _common import ROOT  # noqa: F401  (sets sys.path)

from kezek.fields import fake_scores  # noqa: E402


def main():
    out = ROOT / "outputs"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "scores_FAKE.csv"
    df = fake_scores()
    df.to_csv(path, index=False)
    print(f"wrote {path}: {len(df)} rows ({(df['split'] == 'test').sum()} test), "
          f"{df['label'].mean():.0%} stressed. FAKE, not for the deck.")


if __name__ == "__main__":
    main()
