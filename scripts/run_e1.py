"""E1: does priority order find stressed cells sooner than a row sweep?

20 held-out fields x 3 orders (row sweep, NDVI priority, model priority).
Writes outputs/e1_<commit>_seeds0-19.csv, ..._curves.csv and ..._png, and prints the
numbers that go into the deck word for word.

    python scripts/run_e1.py            # real scores from T2
    python scripts/run_e1.py --fake     # synthetic scores, outputs marked FAKE
"""
from __future__ import annotations

import time
from pathlib import Path

from _common import (base_parser, check_scorer, commit_tag, load_scores_or_exit,  # noqa: E402
                     out_name, parse_sets, set_tag, stamp)  # noqa: E402  (sets sys.path)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from kezek.config import load_config  # noqa: E402
from kezek.fields import build_field  # noqa: E402
from kezek.metrics import curve_grid, d25, resample_curve  # noqa: E402
from kezek.sim import run_mission_full, sweep_time  # noqa: E402

KEZEK = "Kezek"


def orders(cfg):
    """(label, order, scorer). Kezek uses cfg['kezek_scorer']: model (v2), model_v3, or ndvi.

    Re-run on T2's v3 scores:  python scripts/run_e1.py --set kezek_scorer=model_v3
    (the _set-kezek_scorer=model_v3 tag keeps it apart from the headline v2 run).
    """
    return [
        ("Row sweep", "sweep", "model"),
        ("NDVI order", "priority", "ndvi"),
        (f"{KEZEK} ({cfg['kezek_scorer']})", "priority", cfg["kezek_scorer"]),
    ]


def color(label):
    return {"Row sweep": "#7a7a7a", "NDVI order": "#2f7fc1"}.get(label, "#d1495b")


def run(df, cfg, seeds):
    rows, curves = [], []
    xs = curve_grid(cfg["curve_max"], cfg["curve_step"])
    for seed in seeds:
        f = build_field(df, seed, cfg["grid_n"])
        ts = sweep_time(f.stressed, cfg)
        for label, order, scorer in orders(cfg):
            res = run_mission_full(f.scores[scorer], f.stressed, cfg, order, "hybrid")
            rows.append({
                "seed": seed, "order": label,
                "d25": d25(res.curve, ts, f.total_stressed, cfg["d_cutoff"]),
                "total_stressed": f.total_stressed, "t_sweep": ts,
                "t_end_share": res.t_end / ts, "complete": res.complete,
            })
            for x, y in zip(xs, resample_curve(res.curve, ts, f.total_stressed,
                                                cfg["curve_max"], cfg["curve_step"])):
                curves.append({"seed": seed, "order": label, "t_share": x, "found_share": y})
    return pd.DataFrame(rows), pd.DataFrame(curves)


def chart(curves: pd.DataFrame, cfg, title_stamp: str, path: Path, n_fields: int, fake: bool):
    fig, ax = plt.subplots(figsize=(9, 5.4), dpi=150)
    for label, _, _ in orders(cfg):
        g = curves[curves["order"] == label].groupby("t_share")["found_share"]
        x = g.median().index.to_numpy() * 100
        ax.plot(x, g.median().to_numpy() * 100, color=color(label), lw=2.4, label=label)
        ax.fill_between(x, g.quantile(0.25).to_numpy() * 100, g.quantile(0.75).to_numpy() * 100,
                        color=color(label), alpha=0.15, lw=0)
    ax.axvline(cfg["d_cutoff"] * 100, color="black", ls="--", lw=1)
    ax.text(cfg["d_cutoff"] * 100 + 1, 3, f"{cfg['d_cutoff']:.0%} of a full sweep", fontsize=9)
    ax.set_xlim(0, cfg["curve_max"] * 100)
    ax.set_ylim(0, 102)
    ax.set_xlabel("Mission time (% of a full row sweep)")
    ax.set_ylabel("Stressed cells verified (%)")
    ax.set_title(f"E1: discovery curves, median of {n_fields} held-out fields (band = 25th-75th pct)")
    ax.legend(loc="lower right", frameon=False)
    ax.grid(alpha=0.25)
    fig.text(0.01, 0.01, title_stamp, fontsize=7, color="#555")
    if fake:
        fig.text(0.5, 0.5, "FAKE SCORES", fontsize=60, color="red", alpha=0.15,
                 ha="center", va="center", rotation=25)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path)
    plt.close(fig)


def main():
    p = base_parser(__doc__)
    p.add_argument("--n-fields", type=int, default=None, help="default: config n_fields (20)")
    p.add_argument("--seed-start", type=int, default=0)
    a = p.parse_args()
    t0 = time.time()
    sets = parse_sets(a.set)
    cfg = load_config(a.config, **sets)
    n_fields = a.n_fields or cfg["n_fields"]
    seeds = range(a.seed_start, a.seed_start + n_fields)
    df, fake = load_scores_or_exit(a.scores, a.fake)
    check_scorer(df, cfg)
    commit = commit_tag()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    name = out_name("e1", commit, seeds, fake) + set_tag(sets)

    res, curves = run(df, cfg, seeds)
    res.to_csv(out / f"{name}.csv", index=False)
    curves.to_csv(out / f"{name}_curves.csv", index=False)
    chart(curves, cfg, stamp(commit, seeds, fake), out / f"{name}.png", n_fields, fake)

    skipped = res[res["d25"].isna()]["seed"].nunique()
    wide = res.pivot(index="seed", columns="order", values="d25").dropna()
    med = wide.median()
    q1, q3 = wide.quantile(0.25), wide.quantile(0.75)
    kz = orders(cfg)[2][0]
    beats = int((wide[kz] > wide["Row sweep"]).sum())
    beats_ndvi = int((wide[kz] > wide["NDVI order"]).sum())
    cut = f"{cfg['d_cutoff']:.0%}"

    print("=" * 72)
    print(f"E1  {stamp(commit, seeds, fake)}" + (f"  OVERRIDES {sets}" if sets else ""))
    print(f"    {len(wide)} fields used" + (f", {skipped} skipped (no stressed cells)" if skipped else ""))
    print(f"    median stressed cells per field: {res.groupby('seed')['total_stressed'].first().median():.0f} of {cfg['grid_n'] ** 2}")
    print("-" * 72)
    print(f"    D{int(cfg['d_cutoff'] * 100)} (share of stressed cells verified by {cut} of a full sweep)")
    for label, _, _ in orders(cfg):
        print(f"    {label:<15} median {med[label]:6.1%}   IQR {q1[label]:6.1%} - {q3[label]:6.1%}")
    print(f"    Kezek ahead of row sweep on {beats}/{len(wide)} fields; ahead of NDVI order on {beats_ndvi}/{len(wide)}")
    print(f"    All missions completed: {bool(res['complete'].all())}")
    print("-" * 72)
    print("    Deck sentence (copy exactly):" if not fake else "    Deck sentence (FAKE: shows the format only, do NOT copy):")
    print(f"    On fields built from held-out aerial images, Kezek verifies {med[kz]:.0%} of "
          f"stressed cells in the first {cut} of mission time, against {med['Row sweep']:.0%} for a "
          f"row-by-row sweep (median of {len(wide)} fields).")
    if fake:
        print("    !! FAKE SCORES: these numbers are for testing only. Never put them in the deck.")
    print("-" * 72)
    print(f"    wrote {out / (name + '.csv')}")
    print(f"          {out / (name + '_curves.csv')}")
    print(f"          {out / (name + '.png')}")
    print(f"    {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
