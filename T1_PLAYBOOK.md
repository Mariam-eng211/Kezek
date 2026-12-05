# T1 playbook: simulation and allocator

**You own:** the mission simulator, the planners (row sweep, priority, link-loss rule),
the D25 metric, experiments **E1** and **E3**, and the tests.
**Your code never reads images.** It reads T2's `outputs/scores.csv` and gives T3 traces to animate.

**Status on Tue Dec 1:** every T1 item in the build list is written and tested on fake scores.
Your job from here is to **understand it, integrate it, run it on real scores, and defend the numbers.**

---

## v3 (Dec 5): what changed for T1

v3 sells to the company that finances contract farms (pilot: a sugar factory). T1's job in v3:
**prove the drones close the loop, and give the agronomist a daily route.** Everything below is
on top of v2; with the proof pass off, E1 and E3 give exactly the v2 numbers (tested).

| Taskbook item | Where | Status |
|---|---|---|
| Re-run E1 to E3 on v3 scores | `scripts/run_v3_compare.py`; `--set kezek_scorer=model_v3` on `run_e1.py` / `run_e3.py` | Built, tested on fake scores. **Waiting for T2's `score_model_v3` column** |
| Add Tech 2's E4 row | `run_v3_compare.py` reads the newest `outputs/e4_*.csv` | Built. Contract for T2: columns `model` (ndvi, v2, v3), `soil` (normal, lighter), `auc` |
| Proof-of-fix pass | `kezek/sim.py` (`run_mission_full(..., proof=True)`), `ProofRecord`, events `fix_applied`, `fix_proven`, `fix_failed`, `escalated` | Built, tested |
| Proof phase in Mission control + time to prove | `app/views/mission.py`, scenario **Fix and prove (v3)**; markers in `app/common.py` `draw_frame` | Built |
| Farm visit planner | `kezek/planners.py` (`Farm`, `plan_visits`, `visit_priority`), `kezek/visits.py` (`demo_farms`, `run_visits`) | Built, three hand-over cases in `tests/test_visits.py` |
| Hardware: fix-proven message | `kezek/hardware.py` (`signal_proven`), both firmware sketches (`op = 2`, three blinks), Hardware page button | Built. **Re-flash both boards** |
| Stretch: batched sprayer trips | `kezek/planners.py` `batch_sprayer_trips` | Built (greedy, by distance) |

### How the proof pass works (say it this way)

1. A drone confirms a stressed plot. The farmer gets an alert.
2. `fix_delay_ticks` later the farmer treats it (backpack sprayer for a small spot).
3. `proof_wait_ticks` after the treatment the plot is due for a **second flight**. Due proof flights
   compete with new cells: `proof_priority / (1 + distance)` against `score / (1 + distance)`.
4. The re-check says the fix worked (`fix_proven`, the plot's dashboard score drops to
   `score_after_fix`) or not (`fix_failed`: the farmer is alerted and treats again). After
   `max_fix_rounds` treatments a plot that is still stressed is **escalated** to a sprayer.
5. A lost drone hands its proof flight back at the heartbeat timeout; another drone flies it.

Honest limits: days are compressed into ticks (the real wait is about a week), and whether a
treatment works is a deterministic stand-in (`planners.fix_works`, `fix_success_share` = 80%,
an assumption), not data. On demo field 7 the right panel proves 81 of 86 fixes and escalates 5;
discovery in the first 25% of a sweep is unchanged (27 of 86 either way), because proof flights
only start once the first treatments are due. The cost is total mission length.

### Commands

```bash
python -m pytest -q
```

```bash
python scripts/run_v3_compare.py --fake
```

```bash
python scripts/run_v3_compare.py
```

```bash
python scripts/run_e1.py --set kezek_scorer=model_v3
```

```bash
python scripts/run_e3.py --set kezek_scorer=model_v3
```

The third and later commands need T2's `score_model_v3` column in `outputs/scores.csv`; until
then they stop with one plain line. `run_v3_compare.py` writes `outputs/v3_compare_*.csv` and
`.md`: hand the `.md` to T3 (Evidence page) and Business (deck). It also prints the app scorer
rule: switch `experiments.kezek_scorer` to `model_v3` **only** if v3 is not worse than v2 (by
more than 1 point) on E1 and on the E3 no-event, link-loss and drone-loss rows. Otherwise keep
`model` and say so in the table.

### For T3: the buyer dashboard

```python
from kezek.config import load_config
from kezek.fields import get_scores
from kezek.planners import plan_visits
from kezek.visits import demo_farms, run_visits, portfolio_counts

cfg = load_config()
df, fake = get_scores()
farms, truth = demo_farms(df, cfg)            # 124 held-out fields as farms (demo data, US imagery)
today = plan_visits(farms, day=1, per_day=cfg["farms_per_day"], km_per_unit=cfg["km_per_unit"])
season = run_visits(farms, truth, cfg, days=30)
season.state_on(10)                          # {farm_id: status} at the end of day 10
portfolio_counts(season.farms)               # {'flagged': 0, 'waiting_proof': 0, 'proven': ...}
season.sprayer_trips                         # [[farm_id, ...], ...] outbreaks only
```

Farm states: `unscreened` (satellite did not flag it), `flagged`, `waiting_proof`, `proven`,
`clear`, `escalated`. Positions are made up (`demo_radius_km`), farms are US fields: label it.
If T2's `satellite_flag` column exists, it decides which farms are flagged; until then the
riskiest `farm_flag_share` (15%) of farms stand in for the screen.

Proof results for one field: `res.proof_states(t)`, `res.proven_at(t)`, `res.time_to_prove()`,
`res.proof_summary(t_sweep)`, `res.risk_at(t)`.

### Still open for T1

- [ ] Run `run_v3_compare.py` on real scores the day T2 delivers `score_model_v3` and the E4 file.
- [ ] Hardware, decide by day 2: 10 clean claim and link-cut runs in a row, or record the backup video.
- [ ] Ask the factory's agronomists for `farms_per_day` and the real wait before a proof flight.

---

## 1. What is built

| File | What it does | Build-list item |
|---|---|---|
| `kezek/sim.py` | Grid, drones, mission loop, events, `run_mission`, `run_mission_full`, `sweep_time` | P0 sim core, P1 drone loss, P1 link loss |
| `kezek/planners.py` | Snake sweep split into 3 queues; priority = score / (1 + distance); link-loss rule | P0 planners |
| `kezek/metrics.py` | `d25`, `share_by`, `resample_curve` (0–150% of T_sweep in 5% steps) | P0 D25 metric |
| `kezek/fields.py` | Reads and checks `scores.csv`, builds a 12 × 12 field per seed, fake scores | P0 field builder |
| `kezek/scenarios.py` | `run_pair()` for T3's two demo panels; the 4 E3 scenarios | integration |
| `kezek/config.py` | Reads `config.yaml` into a flat dict | rules |
| `scripts/run_e1.py` | E1: 20 fields × 3 orders → CSV, curves CSV, chart, deck sentence | P0 E1 runner |
| `scripts/run_e3.py` | E3: 20 fields × 4 scenarios → CSV, bar chart, deck sentence | P1 E3 runner |
| `scripts/run_demo.py` | One demo run printed like the app; `--png` snapshot; `--json` trace for T3 | demo checks |
| `scripts/make_fake_scores.py` | Writes `outputs/scores_FAKE.csv` in the real format (for T3 too) | unblocking |
| `tests/test_sim.py` | 15 tests, including the 5 from the playbook | P2 pytest |
| `config.yaml` | Every assumption with a measured / cited / assumption tag | rules |
| `.vscode/` | One-click runs (F5) for E1, E3, demo, pytest | |

All of it runs in about 1 second per experiment. The target was under 2 minutes.

### Choices that differ from the playbook skeleton (tell the team)

1. **Drone ids are 1-based** (Drone 1, 2, 3). "Kill drone 2" in the app means `id == 2`. No off-by-one between the app and the event log.
2. **Verifying takes exactly `verify_ticks` ticks.** In the skeleton it took `verify_ticks + 1`. A test pins this.
3. **`curve` and `trace` include tick 0**, so `curve[t] == (t, found)` and `trace[t]` is the frame at tick t. T3 can index both directly.
4. **Row sweep also survives drone loss.** The lost drone's remaining row cells are re-assigned to the others after the heartbeat timeout, so even the baseline never skips a cell.
5. **The mission stops early** when every live drone asked for work and got none (for example, central-only after link loss). There is also a hard cap of about 6× a sweep length.
6. **`run_mission_full`** returns the event log ("Drone 2 lost, 1 cell re-assigned"), the per-tick verification log and the link status that the demo needs. `run_mission` still returns the agreed `(curve, trace, verified)`.

---

## 2. Setup in VS Code (20 minutes, today)

1. Copy this folder into the team repo on a branch named `sim` (Git rules: one branch per part).
2. Open the folder in VS Code. Install the **Python** extension if asked.
3. Terminal (`` Ctrl+` ``):
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. `Ctrl+Shift+P` → **Python: Select Interpreter** → pick `.venv`.
5. Check it works:
   ```bash
   pytest -q
   python scripts/run_e1.py --fake
   python scripts/run_e3.py --fake
   ```
   You should see `15 passed`, then two blocks of numbers, and charts in `outputs/` named `_FAKE`.
6. Commit, push `sim`, open a PR into `main`. After that, file names carry the real commit hash instead of `nogit`.

In VS Code, **Run and Debug (F5)** has ready entries: E1 / E3 with fake or real scores, a demo snapshot and pytest.

---

## 3. Day by day (your column of Plan v2, section 5)

Since the code exists, each block is now *check, integrate, measure* rather than *write*.

### Tue Dec 1: sim running end to end (gate 21:30)
| Block | Do | Done when |
|---|---|---|
| 15–17 | Setup above. Read `sim.py` and `planners.py` top to bottom: you must be able to explain every line to a judge. | `pytest` passes on your laptop |
| 17–19 | Run `run_demo.py --fake --seed 0 --scenario normal --png` and look at the snapshot. Change `verify_ticks` in `config.yaml`, rerun, see what moves. Change it back. | You can explain D25 and T_sweep in one sentence each |
| 19:30–21:30 | Run `make_fake_scores.py` and send T3 `outputs/scores_FAKE.csv` plus section 5 of this file. Agree the scores.csv columns with T2 (section 6). | T3 can call `run_pair()` |
| 21:30–22:30 | Integrate, commit, standup. | **Gate: sim runs end to end with fake scores** ✅ |

### Wed Dec 2: the headline numbers (gate 21:30)
| Block | Do | Done when |
|---|---|---|
| 15–17 | Help T3 wire the Mission tab to `run_pair()`. When T2's rough `scores.csv` lands, run the checks in section 6. | Real file loads without errors |
| 17–19 | `python scripts/run_e1.py` on real scores. Send the CSV and PNG to T3 (Results tab) and the deck sentence to Biz. | **E1 numbers exist** |
| 19:30–21:30 | Sanity: `pytest -q`, then run E1 twice and confirm identical numbers. Look at fields where Kezek loses to the sweep (open the CSV). Check that the stressed share per field is not tiny (see section 6). | Numbers stable across reruns |
| 21:30–22:30 | Review numbers with everyone. If the model does not beat NDVI (T2's kill criterion), use NDVI scores for "Kezek" and change the claim. | Decision written down |

### Thu Dec 3: robustness E3 (gate 21:30)
| Block | Do | Done when |
|---|---|---|
| 15–17 | Drone loss is built. Run `run_demo.py --scenario drone_lost` on a few seeds; check that the grey drone stays frozen and the event log reads well. | Drone loss works |
| 17–19 | Link loss is built (the simple rule from "Substitutes": hybrid drones share claims, central drones hold). Check `--scenario link_lost --png`. | Link loss works |
| 19:30–21:30 | `python scripts/run_e3.py` on real scores; send the chart to T3 and the sentence to Biz. `pytest -q`. | **E3 chart exists** |
| 21:30–22:30 | Full click-through with T3: all 3 scenarios in the app. | **All 3 scenarios run without a crash** |

Optional, only if everything above is green: the auction. You do not need it: the plan says the simple rule gives the same E3 evidence.

### Fri Dec 4: freeze 17:00
- 15–17: bug fixes only. Fresh install on the second laptop: `pip install -r requirements.txt`, `pytest -q`.
- 17–19: **final E1 and E3 runs on a clean commit** (no `-dirty` in the file name). Copy the numbers into the deck exactly as printed. Pick the demo seed with T3 (section 7).
- 19:30: rehearse; drill the Q&A in section 8.

### Sat–Sun at the event
- Sat afternoon, if time allows: `python scripts/run_e1.py --n-fields 50` and the same for E3. Only switch the deck numbers if the whole team agrees before 12:00.
- No code changes after Sat 12:00.

---

## 4. Commands

```bash
pytest -q                                                  # all tests
python scripts/run_e1.py                                   # E1 on outputs/scores.csv
python scripts/run_e3.py                                   # E3 on outputs/scores.csv
python scripts/run_e1.py --fake                            # synthetic scores, outputs marked FAKE
python scripts/run_e1.py --scores path/to/other.csv        # another scores file
python scripts/run_e1.py --n-fields 50                     # more fields (Sat)
python scripts/run_e1.py --set verify_ticks=6              # sensitivity run, file tagged _set-verify_ticks=6
python scripts/run_demo.py --seed 3 --scenario link_lost --png
python scripts/run_demo.py --seed 3 --scenario drone_lost --json outputs/demo_trace.json
python scripts/make_fake_scores.py                         # writes outputs/scores_FAKE.csv
```

**Outputs** (all in `outputs/`, never committed): `e1_<commit>_seeds0-19.csv`, `e1_..._curves.csv`,
`e1_....png`, `e3_<commit>_seeds0-19.csv`, `e3_....png`. A `-dirty` commit means uncommitted changes:
do not use those numbers in the deck.

---

## 5. For T3: how the app calls the sim

```python
from kezek.config import load_config
from kezek.fields import load_scores, build_field
from kezek.scenarios import run_pair, counter_text, DEMO_SCENARIOS

cfg = load_config()
df = load_scores("outputs/scores.csv")        # or "outputs/scores_FAKE.csv" until Wed
field = build_field(df, seed=0)               # 12 x 12; field.image_ids[(r, c)] -> thumbnail name
pair = run_pair(field, "normal", cfg)         # "normal" | "drone_lost" | "link_lost"
# Kill drone 2 at the current frame:  run_pair(field, "drone_lost", cfg, tick=t, drone_id=2)

ts = pair["t_sweep"]
for side in ("left", "right"):
    title = pair[side]["title"]               # "Row sweep" / "Kezek" / "Central-only" / "Hybrid"
    res = pair[side]["result"]                # MissionResult
    for t in range(0, res.t_end + 1, step):
        drones = res.trace[t]                 # [(id, (r, c), alive), ...]; grey if not alive
        done = res.verified_until(t)          # set of cells; field.stressed[cell] -> orange ring
        link_down = not res.link_up[t]        # red GROUND LINK LOST banner
        text = counter_text(res, t, ts)       # "Stressed found 9/31 · mission 25%"
        log = res.events_until(t)             # [{'tick', 'kind', 'text', ...}] for the event log
```

- Scores for the red overlay: `field.scores["model"][(r, c)]` (0–1).
- Pause at 25%: frame `round(0.25 * ts)`.
- The two panels end at different ticks. When one ends, hold its last frame.
- The Results tab reads the PNG/CSV files. **Never type a number into the app.**
- `run_pair` takes a few milliseconds, so call it on every Run press. No caching needed.

---

## 6. For T2: what T1 needs in `outputs/scores.csv`

Columns: `image_id, field_id, split, label, score_ndvi, score_model`. Scores scaled 0–1, **higher = check first**.
The loader checks these and stops with a clear error if they are wrong. A missing model score falls back to NDVI; a missing NDVI score becomes 0, so the cell is checked last but still checked.

T1 uses only `split == "test"` rows and needs at least 144 of them.

Checks to run when the real file lands:
- [ ] `python scripts/run_e1.py` runs without errors.
- [ ] **Stressed share.** The E1 printout shows the median stressed cells per field. If it is under about 10 of 144, D25 jumps in big steps (1 cell = 10%). Tell T2 and Biz; consider more fields.
- [ ] **NDVI direction.** If "NDVI order" is *worse* than the row sweep, T2's NDVI score may be inverted (higher must mean check first).
- [ ] **Leakage.** No `field_id` in test may also appear in train or val (T2 owns this; ask to see the check).

---

## 7. Picking the demo seed (Fri, with T3)

The demo shows one field; the deck shows the median of 20. Pick a seed that is **typical, not the best**:

```bash
python scripts/run_e1.py        # open outputs/e1_<commit>_seeds0-19.csv
```

Choose a seed whose Kezek D25 is close to the median. If a judge asks "did you pick a lucky field?", the answer is
"no: this one is near the median, and the Results tab shows all 20". Write the seed in the deck notes and in the backup video caption.

---

## 8. Q&A you own

| Judge asks | Answer |
|---|---|
| What does the sim model? | A 12 × 12 grid of real held-out aerial images. Each tick a drone moves one cell or spends a tick verifying; verifying takes 3 ticks (an assumption in `config.yaml`). |
| What does it not model? | Flight physics, wind, batteries, radio range, packet loss between drones. Drones hear each other perfectly. A pilot authorizes every real flight. |
| Why percent of a sweep, not minutes? | We did not model real speeds or batteries, so minutes would be a unit we cannot defend. |
| How does Kezek choose the next cell? | Highest score divided by (1 + distance), among cells nobody has claimed. Ties go to the lower row, then column, so every run repeats exactly. |
| Is this CBBA / a swarm? | No. It is a greedy claim rule inspired by auctions: each drone takes the best free cell and tells the others. Three simulated drones. |
| Isn't the row sweep a straw man? | It is what a pilot flies today, with the same three drones, split into three equal pieces. We also compare against NDVI order, which uses our same planner with a formula instead of the model. |
| **Your curve finishes later than the sweep. Why?** | True. Priority order zigzags, so covering *every* cell takes longer (about 1.2× a sweep on our runs; give the real number from the E1 CSV, column `t_end_share`). We optimise for finding problems first, not for covering every cell first. A cooperative cares about the first, and the last cells are the low-score ones. |
| What happens when the link drops? | Central-only drones finish their current cell and hold. Hybrid drones keep taking the best unclaimed cell and share claims among themselves. E3 shows the difference over 20 fields. |
| What happens when a drone dies? | It goes silent. After 5 ticks without a heartbeat, its claimed cell is released and another drone takes it. No cell is skipped: a test checks that every cell is still verified. |
| Why only 1 cell re-assigned? | In priority mode a drone only holds one claimed cell at a time, so that is all there is to release. In the row sweep, the lost drone's whole remaining row piece is re-assigned. Say the number the event log shows. |
| Did you pick a lucky field? | No: section 7. The headline is the median of 20 held-out fields. |
| Does it hold if verifying is slower? | Run `python scripts/run_e1.py --set verify_ticks=6` beforehand and know the answer. |
| Is it optimal? | No. It beats the two baselines we tested. |

**Never say:** autonomous, swarm, decentralized, CBBA, optimal, minutes, hectares, battery time, fault-tolerant / never fails (Plan v2, section 9).

---

## 9. Kill criteria (T1)

- **Wed 21:30:** model does not beat NDVI → Kezek uses NDVI scores. Change one line in `config.yaml`: `kezek_scorer: value: ndvi`. E1, E3 and the app all follow it. Then change the AI claim with Biz ("dispatch on NDVI scores").
- **Thu 19:30:** link loss not working → ship only drone-loss reallocation; remove link loss from the demo and claims. (It works today, so this should not trigger.)
- **Fri 17:00:** anything not working is hidden from the demo, not fixed.

## 10. Assumptions you own (all in `config.yaml`)

| Key | Value | Tag |
|---|---|---|
| `grid_n` | 12 | assumption |
| `n_drones` | 3 | assumption |
| `verify_ticks` | 3 | assumption |
| `heartbeat_timeout` | 5 ticks | assumption |
| `event_at_share` | 40% of T_sweep | assumption |
| `drone_loss_id` | Drone 2 | assumption |
| `kezek_scorer` | model (model_v3 only if run_v3_compare.py says so; ndvi after the kill) | assumption |
| `d_cutoff` | 25% of T_sweep | assumption |
| `n_fields` | 20 | assumption |
| `fix_delay_ticks` (v3) | 10 ticks | assumption |
| `proof_wait_ticks` (v3) | 20 ticks | assumption |
| `fix_success_share` (v3) | 80% | assumption |
| `max_fix_rounds` (v3) | 2 | assumption |
| `proof_priority` (v3) | 1.0 | assumption |
| `score_after_fix` (v3) | 0.1 | assumption |
| `farms_per_day` (v3) | 8 | assumption |
| `proof_wait_days` (v3) | 7 | assumption |
| `km_per_unit` (v3) | 10 km | assumption |
| `farm_flag_share` (v3) | 15% | assumption |
| `farm_stress_share` (v3, demo only) | 50% of plots | assumption |
| `demo_radius_km` (v3, demo only) | 40 km | assumption |
| `sprayer_batch_radius_km` (v3) | 5 km | assumption |
