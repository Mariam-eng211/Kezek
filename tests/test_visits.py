"""v3 farm visit planner (T1): the three hand-over cases for T3, plus the season run.

Run from the repo root:  pytest -q tests/test_visits.py
"""
from __future__ import annotations

from kezek.config import load_config
from kezek.fields import fake_scores
from kezek.planners import Farm, batch_sprayer_trips, plan_visits, visit_priority
from kezek.visits import demo_farms, first_day_all_resolved, portfolio_counts, run_visits

CFG = load_config()


# --- the three cases handed to T3 -------------------------------------------

def test_case1_ranked_by_risk_over_distance_and_capped():
    farms = [
        Farm("near-low", risk=0.30, x_km=2),      # 0.30 / 1.2 = 0.25
        Farm("far-high", risk=0.90, x_km=40),     # 0.90 / 5.0 = 0.18
        Farm("mid", risk=0.60, x_km=10),          # 0.60 / 2.0 = 0.30
        Farm("base", risk=0.20),                  # 0.20 / 1.0 = 0.20
    ]
    plan = plan_visits(farms, day=1, per_day=3)
    assert [v.farm_id for v in plan] == ["mid", "near-low", "base"]
    assert all(v.kind == "check" for v in plan)
    assert abs(plan[0].priority - visit_priority(0.60, 10)) < 1e-12
    assert plan_visits(farms, day=1, per_day=0) == []


def test_case2_proven_clear_escalated_and_unscreened_drop_off():
    farms = [Farm("a", 0.9, status="proven"), Farm("b", 0.9, status="clear"),
             Farm("c", 0.9, status="escalated"), Farm("d", 0.9, status="unscreened"),
             Farm("e", 0.1, x_km=5)]
    assert [v.farm_id for v in plan_visits(farms, day=3, per_day=10)] == ["e"]


def test_case3_waiting_farms_come_back_on_their_due_day():
    farms = [Farm("w", 0.8, status="waiting_proof", proof_due_day=8), Farm("f", 0.2, x_km=30)]
    assert [v.farm_id for v in plan_visits(farms, day=7, per_day=5)] == ["f"]
    on_day = plan_visits(farms, day=8, per_day=5)
    assert [(v.farm_id, v.kind) for v in on_day] == [("w", "proof"), ("f", "check")]
    late = plan_visits(farms, day=12, per_day=1)            # overdue proofs stay on the list
    assert [(v.farm_id, v.kind) for v in late] == [("w", "proof")]


# --- season run and sprayers -------------------------------------------------

def test_demo_portfolio_flags_the_screen_share():
    df = fake_scores()
    farms, truth = demo_farms(df, CFG)
    n_test = df[df["split"] == "test"]["field_id"].nunique()
    assert len(farms) == len(truth) == n_test
    counts = portfolio_counts(farms)
    assert counts["flagged"] == round(CFG["farm_flag_share"] * n_test)
    assert counts["flagged"] + counts["unscreened"] == n_test
    assert all(f.distance_km <= CFG["demo_radius_km"] + 1e-6 for f in farms)
    again, _ = demo_farms(df, CFG)
    assert [(f.id, f.x_km, f.y_km) for f in farms] == [(f.id, f.x_km, f.y_km) for f in again]


def test_satellite_flag_column_wins_when_present():
    df = fake_scores()
    test_fields = sorted(df[df["split"] == "test"]["field_id"].unique())
    df["satellite_flag"] = df["field_id"].isin(test_fields[:3]).astype(int)
    farms, _ = demo_farms(df, CFG)
    assert sorted(f.id for f in farms if f.status == "flagged") == test_fields[:3]


def test_season_resolves_every_flagged_farm():
    df = fake_scores()
    farms, truth = demo_farms(df, CFG)
    season = run_visits(farms, truth, CFG, days=40)
    assert all(f.status == "flagged" or f.status == "unscreened" for f in farms)   # input untouched
    end = portfolio_counts(season.farms)
    assert end["flagged"] == 0 and end["waiting_proof"] == 0
    flagged = [f.id for f in farms if f.status == "flagged"]
    for fid in flagged:
        want = {"proven", "escalated"} if truth[fid] else {"clear"}
        assert season.state_on(40)[fid] in want
    day = first_day_all_resolved(season)
    assert day is not None and day <= 40
    for d in season.days:
        assert len(d.visits) <= CFG["farms_per_day"]
        for v in d.visits:
            if v.kind == "proof":   # a proof visit never comes before its due day
                assert any(v.farm_id in e.outcomes and e.day <= d.day - CFG["proof_wait_days"]
                           for e in season.days)


def test_sprayer_trips_group_close_farms():
    farms = [Farm("a", 1, x_km=10, y_km=0, status="escalated"),
             Farm("b", 1, x_km=12, y_km=1, status="escalated"),
             Farm("c", 1, x_km=-20, y_km=5, status="escalated"),
             Farm("d", 1, x_km=11, y_km=0, status="proven")]
    assert batch_sprayer_trips(farms, radius_km=5) == [["a", "b"], ["c"]]
    assert batch_sprayer_trips(farms, radius_km=100) == [["a", "b", "c"]]
    assert batch_sprayer_trips([], 5) == []
