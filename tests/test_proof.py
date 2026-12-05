"""v3 proof-of-fix pass (T1). Run from the repo root:  pytest -q tests/test_proof.py"""
from __future__ import annotations

import pytest

from kezek.config import load_config
from kezek.fields import build_field, fake_scores, has_scorer
from kezek.planners import choose_task, fix_works
from kezek.scenarios import make_events, run_pair
from kezek.sim import Drone, run_mission_full, sweep_time

CFG = load_config()


@pytest.fixture(scope="module")
def fields():
    df = fake_scores()
    return [build_field(df, seed, CFG["grid_n"]) for seed in range(4)]


def proof_run(f, events=None, **cfg):
    c = dict(CFG, **cfg)
    return run_mission_full(f.scores["model"], f.stressed, c, "priority", "hybrid", events,
                            proof=True, fix_seed=f.seed)


def test_proof_off_changes_nothing(fields):
    """E1 and E3 numbers must not move: proof=False gives exactly the v2 mission."""
    for f in fields:
        a = run_mission_full(f.scores["model"], f.stressed, CFG, "priority", "hybrid")
        b = run_mission_full(f.scores["model"], f.stressed, CFG, "priority", "hybrid", proof=False)
        assert a.curve == b.curve and a.trace == b.trace and a.verify_log == b.verify_log
        assert not a.proofs and a.proof_complete
        assert not any(e["kind"].startswith("fix") for e in a.event_log)


def test_every_flagged_plot_ends_proven_or_escalated(fields):
    for f in fields:
        res = proof_run(f)
        assert res.complete and res.proof_complete
        flagged = {c for _, c, _, s in res.verify_log if s}
        assert set(res.proofs) == flagged
        sm = res.proof_summary()
        assert sm["proven"] + sm["escalated"] == sm["flagged"] == f.total_stressed
        assert sm["unresolved"] == 0


def test_fix_proven_follows_fix_applied_on_the_same_cell(fields):
    for f in fields:
        res = proof_run(f)
        seen_fix = {}
        flag_tick = {c: t for t, c, _, s in res.verify_log if s}
        for e in res.event_log:
            if e["kind"] == "fix_applied":
                assert e["tick"] > flag_tick[e["cell"]]
                seen_fix[e["cell"]] = e["tick"]
            if e["kind"] in ("fix_proven", "fix_failed", "escalated"):
                assert e["cell"] in seen_fix, e
                # the proof flight only starts once the plot is due
                assert e["tick"] >= seen_fix[e["cell"]] + CFG["proof_wait_ticks"]


def test_first_pass_never_verifies_a_cell_twice(fields):
    for f in fields:
        res = proof_run(f)
        cells = [c for _, c, _, _ in res.verify_log]
        assert len(cells) == len(set(cells)) == 144


def test_failed_fix_is_treated_again_then_escalated(fields):
    for f in fields:
        res = proof_run(f, max_fix_rounds=2)
        for cell, rec in res.proofs.items():
            assert 1 <= len(rec.fix_ticks) <= 2
            assert len(rec.check_ticks) == len(rec.fix_ticks)
            if rec.escalated_tick is not None:
                assert len(rec.fix_ticks) == 2 and rec.proven_tick is None
    # with one round, every failed fix is escalated straight away
    res = proof_run(fields[0], max_fix_rounds=1, fix_success_share=0.0)
    assert all(len(r.fix_ticks) == 1 and r.escalated_tick is not None for r in res.proofs.values())
    res = proof_run(fields[0], fix_success_share=1.0)
    assert all(r.proven_tick is not None and len(r.fix_ticks) == 1 for r in res.proofs.values())


def test_states_move_in_order(fields):
    res = proof_run(fields[1])
    for cell, rec in res.proofs.items():
        assert rec.state_at(rec.flag_tick - 1) is None
        assert rec.state_at(rec.flag_tick) == "flagged"
        assert rec.state_at(rec.fix_ticks[0]) == "fixed"
        end = rec.state_at(res.t_end)
        assert end in ("proven", "escalated")
    assert res.proven_at(res.t_end) == len(res.time_to_prove())
    assert all(x > 0 for x in res.time_to_prove())


def test_risk_drops_only_for_proven_plots(fields):
    res = proof_run(fields[2])
    risk = res.risk_at(res.t_end)
    for cell, rec in res.proofs.items():
        if rec.proven_tick is not None:
            assert risk[cell] <= CFG["score_after_fix"]
        else:
            assert risk[cell] == res.scores[cell]


def test_a_lost_drone_does_not_lose_a_pending_proof(fields):
    """Kill Drone 2 while it is flying to a proof plot: the proof is handed back and still done."""
    hit = 0
    for f in fields:
        base = proof_run(f)
        verified_by = {c: t for t, c, _, _ in base.verify_log}
        # A loss at tick t freezes the target Drone 2 had at the end of tick t - 1. Pick ticks
        # where that target is a plot checked earlier = a proof flight.
        ticks = [t for t in range(2, base.t_end)
                 if (tgt := base.targets[t - 1].get(2)) is not None and verified_by.get(tgt, 10 ** 9) < t - 1]
        if not ticks:
            continue
        t = ticks[len(ticks) // 2]
        res = proof_run(f, {"drone_loss_tick": t, "drone_loss_id": 2})
        assert res.complete and res.proof_complete, f.seed
        lost = [e for e in res.event_log if e["kind"] == "drone_lost"]
        assert lost and "proof flight" in lost[0]["text"]
        assert not any(e.get("drone") == 2 and e["tick"] > t for e in res.event_log
                       if e["kind"] in ("fix_proven", "fix_failed"))
        hit += 1
    assert hit >= 2


def test_central_mode_holds_proof_flights_when_the_link_drops(fields):
    f = fields[0]
    ts = sweep_time(f.stressed, CFG)
    ev = make_events("link", ts, CFG)
    res = run_mission_full(f.scores["model"], f.stressed, CFG, "priority", "central", ev, proof=True)
    assert not res.proof_complete
    assert res.event_log[-1]["kind"] == "stalled"


def test_choose_task_prefers_a_near_proof_over_a_far_cell():
    d = Drone(1, (0, 0))
    scores = {(r, c): 0.0 for r in range(4) for c in range(4)}
    scores[(3, 3)] = 0.9                       # 0.9 / 7 = 0.13
    cell, kind = choose_task(d, "priority", "hybrid", True, scores, set(), set(), [], [(0, 1)], 1.0)
    assert (cell, kind) == ((0, 1), "proof")   # 1.0 / 2 = 0.5
    scores[(0, 2)] = 1.0                       # 1.0 / 3 = 0.33 < 0.5: proof still wins
    assert choose_task(d, "priority", "hybrid", True, scores, set(), set(), [], [(0, 1)], 1.0)[1] == "proof"
    # a tiny proof weight loses to a good cell
    assert choose_task(d, "priority", "hybrid", True, scores, set(), set(), [], [(0, 1)], 0.1) == ((0, 2), "check")
    # central-only with the link down: no orders at all
    assert choose_task(d, "priority", "central", False, scores, set(), set(), [], [(0, 1)], 1.0) == (None, "check")


def test_fix_works_is_stable_and_near_the_share():
    assert fix_works("7|C8", 1, 0.8) == fix_works("7|C8", 1, 0.8)
    hits = sum(fix_works(f"{s}|cell{i}", 1, 0.8) for s in range(10) for i in range(144))
    assert 0.75 < hits / 1440 < 0.85
    assert not any(fix_works(f"k{i}", 1, 0.0) for i in range(100))
    assert all(fix_works(f"k{i}", 1, 1.0) for i in range(100))


def test_run_pair_proof_scenario(fields):
    p = run_pair(fields[3], "proof", CFG)
    left, right = p["left"]["result"], p["right"]["result"]
    assert not left.proof and right.proof
    assert right.proof_complete and right.t_end >= left.t_end
    # proof flights only start after the first treatments, so early discovery is the same
    t_early = CFG["fix_delay_ticks"] + CFG["proof_wait_ticks"]
    assert left.curve[:t_early + 1] == right.curve[:t_early + 1]


def test_fake_scores_have_v3_and_fields_use_it():
    df = fake_scores()
    assert has_scorer(df, "model_v3")
    f = build_field(df, 0)
    assert set(f.scores) == {"ndvi", "model", "model_v3"}
    old = build_field(df.drop(columns=["score_model_v3"]), 0)
    assert set(old.scores) == {"ndvi", "model"}
    assert old.scores["model"] == f.scores["model"]      # adding v3 left v2 untouched
    # run_pair falls back to v2 scores when config asks for v3 but the column is missing
    p = run_pair(old, "normal", dict(CFG, kezek_scorer="model_v3"))
    assert p["right"]["result"].complete
