"""E3: does the work survive a lost ground link or a lost drone?

Same fields as E1, model scores, priority order. Four scenarios: no event, link loss
central-only, link loss hybrid, drone loss hybrid. Events happen at 40% of T_sweep.
Metric: share of stressed cells verified by T_sweep (one full row-sweep time).

    python scripts/run_e3.py            # real scores from T2
    python scripts/run_e3.py --fake     # synthetic scores, outputs marked FAKE
    python scripts/run_e3.py --set kezek_scorer=model_v3   # v3 scores, once T2 adds them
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
from kezek.metrics import share_by  # noqa: E402
from kezek.scenarios import E3_SCENARIOS, make_events  # noqa: E402
from kezek.sim import run_mission_full, sweep_time  # noqa: E402

COLORS = ["#7a7a7a", "#e0a030", "#d1495b", "#2f7fc1"]


def run(df, cfg, seeds):
    rows = []
    for seed in seeds:
        f = build_field(df, seed, cfg["grid_n"])
        ts = sweep_time(f.stressed, cfg)
        for label, order, mode, kind in E3_SCENARIOS:
            ev = make_events(kind, ts, cfg)
            res = run_mission_full(f.scores[cfg["kezek_scorer"]], f.stressed, cfg, order, mode, ev)
            reassigned = sum(e["cells"] for e in res.event_log if e["kind"] == "drone_lost")
            rows.append({
                "seed": seed, "scenario": label,
                "stressed_by_tsweep": share_by(res.curve, ts, f.total_stressed, 1.0),
                "all_cells_verified": len(res.verified) / (cfg["grid_n"] ** 2),
                "complete": res.complete, "t_end_share": res.t_end / ts,
                "event_tick": ev.get("link_loss_tick", ev.get("drone_loss_tick")),
                "t_sweep": ts, "cells_reassigned": reassigned,
                "total_stressed": f.total_stressed,
            })
    return pd.DataFrame(rows)


def chart(res: pd.DataFrame, cfg, title_stamp: str, path: Path, n_fields: int, fake: bool):
    labels = [s[0] for s in E3_SCENARIOS]
    g = res.groupby("scenario")["stressed_by_tsweep"]
    med = g.median().reindex(labels) * 100
    lo = med - g.quantile(0.25).reindex(labels) * 100
    hi = g.quantile(0.75).reindex(labels) * 100 - med
    fig, ax = plt.subplots(figsize=(9, 5.4), dpi=150)
    bars = ax.bar(range(len(labels)), med.to_numpy(), color=COLORS, width=0.6,
                  yerr=[lo.to_numpy(), hi.to_numpy()], capsize=6, error_kw={"lw": 1.2})
    for b, v in zip(bars, med.to_numpy()):
        ax.text(b.get_x() + b.get_width() / 2, v / 2, f"{v:.0f}%", ha="center", va="center",
                color="white", fontsize=13, fontweight="bold")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels([lab.replace(", ", ",\n") for lab in labels])
    ax.set_ylim(0, 105)
    ax.set_ylabel("Stressed cells verified by T_sweep (%)")
    ax.set_title(f"E3: event at {cfg['event_at_share']:.0%} of the mission, "
                 f"median of {n_fields} held-out fields (bars = 25th-75th pct)")
    ax.grid(axis="y", alpha=0.25)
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
    name = out_name("e3", commit, seeds, fake) + set_tag(sets)

    res = run(df, cfg, seeds)
    res.to_csv(out / f"{name}.csv", index=False)
    chart(res, cfg, stamp(commit, seeds, fake), out / f"{name}.png", n_fields, fake)

    labels = [s[0] for s in E3_SCENARIOS]
    g = res.groupby("scenario")
    med = g["stressed_by_tsweep"].median().reindex(labels)
    allv = g["all_cells_verified"].median().reindex(labels)
    done = g["complete"].mean().reindex(labels)
    ev = f"{cfg['event_at_share']:.0%}"

    print("=" * 72)
    print(f"E3  {stamp(commit, seeds, fake)}" + (f"  OVERRIDES {sets}" if sets else ""))
    print(f"    Kezek scores: {cfg['kezek_scorer']}; events at {ev} of T_sweep; drone lost = Drone {cfg['drone_loss_id']}; "
          f"heartbeat timeout {cfg['heartbeat_timeout']} ticks")
    print("-" * 72)
    print(f"    {'scenario':<26}{'stressed by T_sweep':>20}{'all cells, end':>16}{'fields complete':>17}")
    for lab in labels:
        print(f"    {lab:<26}{med[lab]:>20.1%}{allv[lab]:>16.1%}{done[lab]:>17.0%}")
    dl = res[res["scenario"] == "Drone loss, hybrid"]["cells_reassigned"]
    print(f"    Drone loss: median {dl.median():.0f} cell(s) re-assigned at heartbeat timeout")
    print("-" * 72)
    print("    Deck sentence (copy exactly):" if not fake else "    Deck sentence (FAKE: shows the format only, do NOT copy):")
    print(f"    In simulation, after the link dropped at {ev}, hybrid mode still verified "
          f"{med['Link loss, hybrid']:.0%} of stressed cells vs {med['Link loss, central-only']:.0%} "
          f"for central-only, over {n_fields} fields.")
    if fake:
        print("    !! FAKE SCORES: these numbers are for testing only. Never put them in the deck.")
    print("-" * 72)
    print(f"    wrote {out / (name + '.csv')}")
    print(f"          {out / (name + '.png')}")
    print(f"    {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
