"""T1 tests. Run from the repo root:  pytest -q

The first five are the ones in the playbook (T1 guide, step 7). The rest pin down the
mechanics the deck numbers depend on.
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from kezek.config import load_config
from kezek.fields import build_field, clean_scores, fake_scores
from kezek.metrics import d25, resample_curve
from kezek.planners import choose_priority, snake_path, sweep_queues
from kezek.scenarios import E3_SCENARIOS, make_events, run_pair
from kezek.sim import run_mission, run_mission_full, sweep_time

CFG = load_config()
ORDERS = [("sweep", "model"), ("priority", "ndvi"), ("priority", "model")]


@pytest.fixture(scope="module")
def df():
    return fake_scores()


@pytest.fixture(scope="module")
def fields(df):
    return [build_field(df, seed, CFG["grid_n"]) for seed in range(5)]


def no_double_verify(res):
    cells = [c for _, c, _, _ in res.verify_log]
    return len(cells) == len(set(cells))


# --- the five playbook tests ------------------------------------------------

def test_no_cell_verified_twice(fields):
    for f in fields:
        ts = sweep_time(f.stressed, CFG)
        for order, scorer in ORDERS:
            for _, o, mode, kind in E3_SCENARIOS:
                res = run_mission_full(f.scores[scorer], f.stressed, CFG, order, mode,
                                       make_events(kind, ts, CFG))
                assert no_double_verify(res), (f.seed, order, mode, kind)


def test_every_cell_verified_without_events(fields):
    for f in fields:
        for order, scorer in ORDERS:
            res = run_mission_full(f.scores[scorer], f.stressed, CFG, order, "hybrid")
            assert res.complete and len(res.verified) == 144, (f.seed, order)


def test_drone_loss_hybrid_still_verifies_every_cell(fields):
    for f in fields:
        ts = sweep_time(f.stressed, CFG)
        for order, scorer in ORDERS:  # also sweep: the lost drone's rows are re-assigned
            for frac in (0.05, 0.4, 0.9):
                ev = make_events("drone", ts, CFG, tick=round(frac * ts))
                res = run_mission_full(f.scores[scorer], f.stressed, CFG, order, "hybrid", ev)
                assert res.complete, (f.seed, order, frac)
                assert any(e["kind"] == "drone_lost" for e in res.event_log)


def test_same_seed_same_curve(df):
    a, b = build_field(df, 7), build_field(df, 7)
    assert a.image_ids == b.image_ids
    ra = run_mission(a.scores["model"], a.stressed, CFG)
    rb = run_mission(b.scores["model"], b.stressed, CFG)
    assert ra[0] == rb[0] and ra[1] == rb[1] and ra[2] == rb[2]
    assert build_field(df, 8).image_ids != a.image_ids


def test_link_loss_central_stops_taking_new_cells(fields):
    for f in fields:
        ts = sweep_time(f.stressed, CFG)
        ev = make_events("link", ts, CFG)
        t_loss = ev["link_loss_tick"]
        res = run_mission_full(f.scores["model"], f.stressed, CFG, "priority", "central", ev)
        assert not res.complete
        # After the link drops, each drone may finish at most the one cell it already had.
        after = [d for t, _, d, _ in res.verify_log if t >= t_loss]
        assert all(after.count(d) <= 1 for d in set(after))
        # No drone gets a new target once the link is down.
        for t in range(t_loss, len(res.targets)):
            for did, tgt in res.targets[t].items():
                assert tgt is None or tgt == res.targets[t_loss - 1][did]


# --- mechanics --------------------------------------------------------------

def tiny(n=4, stressed_cells=()):
    st = {(r, c): (r, c) in stressed_cells for r in range(n) for c in range(n)}
    return st


def test_verify_takes_exactly_verify_ticks():
    cfg = load_config(n_drones=1, verify_ticks=3)
    st = tiny(2)
    res = run_mission_full({c: 0.0 for c in st}, st, cfg, "sweep")
    # Path (0,0)->(0,1)->(1,1)->(1,0): 4 cells x 3 verify ticks + 3 moves = 15 ticks.
    assert res.t_end == 15
    assert [t for t, *_ in res.verify_log] == [3, 7, 11, 15]


def test_snake_and_queues_partition_the_grid():
    path = snake_path(12)
    assert len(path) == len(set(path)) == 144
    assert path[11] == (0, 11) and path[12] == (1, 11)  # row 1 runs right to left
    qs = sweep_queues(12, 3)
    assert [len(q) for q in qs] == [48, 48, 48]
    assert sum(qs, []) == path
    assert sorted(len(q) for q in sweep_queues(5, 3)) == [8, 8, 9]


def test_priority_rule_and_ties():
    scores = {(0, 0): 0.1, (0, 3): 0.9, (3, 3): 0.9, (1, 0): 0.5}
    # 0.9/4 = 0.225 at (0,3); 0.5/2 = 0.25 at (1,0) -> (1,0) wins
    assert choose_priority((0, 0), scores, set(), set()) == (1, 0)
    # equal value -> lower row, then lower column
    assert choose_priority((0, 0), {(0, 1): 0.5, (1, 0): 0.5}, set(), set()) == (0, 1)
    assert choose_priority((0, 0), scores, {(1, 0)}, {(0, 3)}) == (3, 3)
    assert choose_priority((0, 0), {(0, 1): 0.5}, {(0, 1)}, set()) is None


def test_priority_finds_planted_stress_before_sweep():
    n = 12
    hot = {(11, 11), (11, 10), (10, 11)}
    st = tiny(n, hot)
    scores = {c: (1.0 if c in hot else 0.0) for c in st}
    ts = sweep_time(st, CFG)
    pr = run_mission_full(scores, st, CFG, "priority")
    sw = run_mission_full(scores, st, CFG, "sweep")
    assert d25(pr.curve, ts, 3) == 1.0
    assert d25(sw.curve, ts, 3) < 1.0


def test_curve_is_indexed_by_tick(fields):
    f = fields[0]
    res = run_mission_full(f.scores["model"], f.stressed, CFG)
    assert [t for t, _ in res.curve] == list(range(res.t_end + 1))
    assert len(res.trace) == len(res.curve) == len(res.link_up)
    assert res.curve[-1][1] == f.total_stressed
    found = [x for _, x in res.curve]
    assert found == sorted(found)
    assert len(res.verified_until(res.t_end)) == 144


def test_d25_and_resample():
    curve = [(0, 0), (10, 2), (25, 5), (40, 8), (100, 10)]
    assert d25(curve, 100, 10) == 0.5
    assert math.isnan(d25(curve, 100, 0))
    r = resample_curve(curve, 100, 10, 1.5, 0.05)
    assert len(r) == 31 and r[0] == 0 and r[5] == 0.5 and r[-1] == 1.0
    assert np.all(np.diff(r) >= 0)


def test_lost_drone_is_grey_and_frozen(fields):
    f = fields[1]
    ts = sweep_time(f.stressed, CFG)
    ev = make_events("drone", ts, CFG, drone_id=2)
    res = run_mission_full(f.scores["model"], f.stressed, CFG, "priority", "hybrid", ev)
    t = ev["drone_loss_tick"]
    pos = {d: p for d, p, _ in res.trace[t]}[2]
    for frame in res.trace[t:]:
        d2 = [x for x in frame if x[0] == 2][0]
        assert d2[2] is False and d2[1] == pos
    assert all(d != 2 for tk, _, d, _ in res.verify_log if tk >= t)


def test_run_pair_all_scenarios(fields):
    f = fields[2]
    for sc in ("normal", "drone_lost", "link_lost"):
        p = run_pair(f, sc, CFG)
        assert p["t_sweep"] > 0
        assert p["left"]["result"].n == p["right"]["result"].n == 12
    p = run_pair(f, "link_lost", CFG)
    assert not p["left"]["result"].complete and p["right"]["result"].complete


def test_missing_model_scores_fall_back_to_ndvi(df):
    bad = df.head(200).copy()
    bad.loc[:9, "score_model"] = np.nan
    with pytest.warns(UserWarning):
        out = clean_scores(bad)
    assert out["score_model"].isna().sum() == 0
    assert (out.loc[:9, "score_model"] == out.loc[:9, "score_ndvi"]).all()


def test_scores_must_be_0_to_1(df):
    bad = df.head(50).copy()
    bad.loc[0, "score_model"] = 3.0
    with pytest.raises(ValueError):
        clean_scores(bad)
