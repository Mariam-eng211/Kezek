"""One demo run, printed the way the Mission tab will show it. Use it to pick the demo seed.

    python scripts/run_demo.py --fake --seed 3 --scenario normal
    python scripts/run_demo.py --fake --seed 3 --scenario link_lost --png
    python scripts/run_demo.py --seed 3 --scenario drone_lost --json outputs/demo_trace.json

--png  saves a snapshot of both panels at 25% of the mission (for checking and slides)
--json saves both traces for T3 (pre-rendered video fallback)
"""
from __future__ import annotations

import json
from pathlib import Path

from _common import base_parser, commit_tag, load_scores_or_exit, parse_sets  # noqa: E402  (sets sys.path)

from kezek.config import load_config  # noqa: E402
from kezek.fields import build_field  # noqa: E402
from kezek.metrics import d25  # noqa: E402
from kezek.scenarios import DEMO_SCENARIOS, counter_text, run_pair  # noqa: E402


def snapshot(pair, field, t, path, fake):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    n = field.n
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.4), dpi=130)
    score = np.array([[field.scores["model"][(r, c)] for c in range(n)] for r in range(n)])
    for ax, side in zip(axes, ("left", "right")):
        res = pair[side]["result"]
        tt = min(t, res.t_end)
        ax.imshow(score, cmap="Reds", vmin=0, vmax=1, alpha=0.55)
        for cell in res.verified_until(tt):
            r, c = cell
            if field.stressed[cell]:
                ax.add_patch(plt.Circle((c, r), 0.38, fill=False, ec="#ff8c00", lw=2.5))
            else:
                ax.plot(c, r, marker="$\\checkmark$", color="#1a9850", ms=11)
        for did, (r, c), alive in res.trace[tt]:
            ax.plot(c, r, "o", ms=17, color="#1f4e79" if alive else "#9e9e9e", mec="white")
            ax.text(c, r, str(did), color="white", ha="center", va="center", fontsize=9, weight="bold")
        if not res.link_up[tt]:
            ax.text(n / 2 - 0.5, -0.9, "GROUND LINK LOST", color="white", ha="center",
                    weight="bold", bbox={"facecolor": "#c62828", "pad": 4})
        ax.set_title(f"{pair[side]['title']}\n{counter_text(res, tt, pair['t_sweep'])}")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlim(-0.5, n - 0.5)
        ax.set_ylim(n - 0.5, -1.5)
    if fake:
        fig.text(0.5, 0.5, "FAKE SCORES", fontsize=60, color="red", alpha=0.15,
                 ha="center", va="center", rotation=25)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    p = base_parser(__doc__)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--scenario", default="normal", choices=list(DEMO_SCENARIOS))
    p.add_argument("--at", type=float, default=0.25, help="snapshot time, share of T_sweep")
    p.add_argument("--png", action="store_true")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    cfg = load_config(a.config, **parse_sets(a.set))
    df, fake = load_scores_or_exit(a.scores, a.fake)
    field = build_field(df, a.seed, cfg["grid_n"])
    pair = run_pair(field, a.scenario, cfg)
    ts = pair["t_sweep"]
    t_at = int(a.at * ts)  # floor, same cut-off as D25 and the app

    print(f"seed {a.seed} · scenario {a.scenario} · T_sweep {ts} ticks · "
          f"{field.total_stressed} stressed of {field.n ** 2}" + (" · FAKE" if fake else ""))
    if pair["event_tick"]:
        print(f"event at tick {pair['event_tick']} ({pair['event_tick'] / ts:.0%} of T_sweep)")
    for side in ("left", "right"):
        res = pair[side]["result"]
        print(f"\n[{pair[side]['title']}]  at {a.at:.0%}: {counter_text(res, t_at, ts)}")
        print(f"   D25 {d25(res.curve, ts, res.total_stressed, cfg['d_cutoff']):.1%} · "
              f"ends at {res.t_end / ts:.0%} of T_sweep · complete: {res.complete}")
        for e in res.event_log:
            print(f"   tick {e['tick']:>4} ({e['tick'] / ts:4.0%})  {e['text']}")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.png:
        path = out / f"demo_{commit_tag()}_seed{a.seed}_{a.scenario}{'_FAKE' if fake else ''}.png"
        snapshot(pair, field, t_at, path, fake)
        print(f"\nwrote {path}")
    if a.json:
        blob = {"seed": a.seed, "scenario": a.scenario, "t_sweep": ts, "fake": fake,
                "event_tick": pair["event_tick"], "commit": commit_tag(),
                "image_ids": [[field.image_ids[(r, c)] for c in range(field.n)] for r in range(field.n)]}
        for side in ("left", "right"):
            res = pair[side]["result"]
            blob[side] = {
                "title": pair[side]["title"],
                "curve": res.curve,
                "trace": [[[d, list(pos), alive] for d, pos, alive in frame] for frame in res.trace],
                "verify_log": [[t, list(c), d, s] for t, c, d, s in res.verify_log],
                "event_log": res.event_log,
                "link_up": res.link_up,
            }
        Path(a.json).write_text(json.dumps(blob))
        print(f"wrote {a.json}")


if __name__ == "__main__":
    main()
