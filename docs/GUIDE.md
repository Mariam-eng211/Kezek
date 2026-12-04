# How Kezek works: the complete guide

Read this once from top to bottom. Every later doc (app tour, pitch, Q&A) assumes it.

## 1. The project in one minute

**Problem.** A cooperative manages dozens of small plots (FAO: about 1 million small family farms
in Kyrgyzstan, about 2.7 ha each). Walking every plot takes days, so drying, weeds and nutrient
problems are found late.

**Idea.** Take one aerial photo per plot, let a small AI model rank the plots by how likely they are
stressed, and send drones to the most suspicious plots first. The drones split the work among
themselves, so the mission continues even if the ground station's radio link drops.

**What we built.** A laptop app with a simulator, a trained model, three experiments (E1-E3), a 3D
digital twin, a farmer dashboard, a business case, and an ESP32 radio stand-in.

**The one claim.** On fields built from real aerial images the model never saw, Kezek's simulated
drones verify **31.8%** of the stressed plots in the first 25% of mission time, against **23.4%** for
a standard row-by-row sweep (median of 20 fields).

## 2. Where the AI comes in

The AI is T2's model. It does one job, **before the drones move**: it looks at the photo of each plot
and gives it a score from 0 to 1, "how likely this plot is stressed".

| Stage | What happens | AI? |
|---|---|---|
| 1. Look | One overview photo per plot. Real life: a quick high pass. Sim: a held-out dataset photo. | no |
| 2. **Score** | **The model scores all 144 plots** (`score_model` in `outputs/scores.csv`) | **yes** |
| 3. Dispatch | Each drone flies to the open plot with the best score / (1 + distance) | uses the scores |
| 4. Verify | The drone checks the plot up close; a person makes the final call | no |
| 5. Report | The farmer dashboard lists plots by AI priority, confirmed problems first | uses the scores |

The AI does **not** fly the drones, does not run on the ESP32, and does not diagnose. The link-loss
result (E3) comes from the coordination rules, not from AI. Say this honestly; it is a strength:
the rules are simple, testable and predictable.

## 3. The data

- **Dataset:** Agriculture-Vision (Chiu et al., CVPR 2020). Aerial photos of US farmland, taken from
  aircraft (**not satellite**), 2017 release. Four channels: red, green, blue, near-infrared (NIR).
  512 x 512 px crops, 10-20 cm per pixel.
- **Masks:** for every image, hand-drawn masks show where each problem class is.
- **Label rule (T2):** an image is *stressed* if drydown, nutrient deficiency, weed cluster or
  water covers at least **5%** of its valid area (`config.yaml`, `t2.label_min_share`).
- **Split by field, never by image.** File names start with the field ID. Photos from one farm field
  are only ever in one set, so the model cannot memorise a farm and look better than it is.

| Set | Images | Fields | Stressed |
|---|---|---|---|
| train | 4,285 | 355 | 62.6% |
| validation | 1,960 | 123 | 65.3% |
| test | 1,729 | 124 | 60.7% |

- **Licence:** non-commercial research only; never post the images publicly (repo, deck, public
  video). So `outputs/` (scores, thumbnails, model) is git-ignored and travels by USB stick. The
  commercial product must be retrained on local images. See `docs/DATA_LICENSE.md`.

## 4. The AI model (T2)

### 4.1 Features: 15 numbers per photo (`kezek/features.py`)

| Feature | Meaning |
|---|---|
| `r_mean`, `g_mean`, `b_mean`, `nir_mean` | Average brightness of red, green, blue, near-infrared |
| `r_std`, `g_std`, `b_std`, `nir_std` | How uneven each channel is (patchiness) |
| `ndvi_mean`, `ndvi_std` | NDVI = (NIR - red) / (NIR + red): the classic "greenness" index, average and spread |
| `ndvi_p10`, `ndvi_p50`, `ndvi_p90` | NDVI of the driest 10%, the median, the greenest 10% of pixels |
| `ndvi_low_share` | Share of pixels with NDVI below 0.3 (bare or struggling) |
| `green_texture` | Edge strength in the green channel: rows, gaps, weed clumps |

Healthy leaves reflect a lot of near-infrared and absorb red, so NDVI is high on healthy crops.
But NDVI alone only measures greenness. The model also sees colour, patchiness and texture.

### 4.2 Model (`kezek/model.py`)

- **Type:** `HistGradientBoostingClassifier` from scikit-learn: hundreds of small decision trees,
  each one correcting the previous ones' mistakes. Fast on a laptop CPU, no GPU.
- **Training:** `scripts/make_scores.py`. Settings chosen by a small grid search
  (learning rate, tree size, regularisation) scored **on validation only**. Best:
  learning rate 0.1, 15 leaves, L2 1.0. `class_weight="balanced"` so both classes count equally.
- **Kill rule, set in advance:** if the model did not beat NDVI on validation by more than its own
  seed-to-seed spread, the AI claim would be dropped (`kezek_scorer: ndvi` in `config.yaml`).
  Result: validation AUC model 0.835 vs NDVI 0.580; spread across 5 seeds 0.017. **Passed.**
- **NDVI baseline:** three label-free NDVI variants; the best on validation was "higher NDVI =
  check first" (AUC 0.58 on validation). On the test fields it ranked **below random** (0.43):
  greenness does not generalise across farms. That is the reason for a trained model.
- **Test, touched once:** AUC 0.836 (validation 0.835, so no sign of leakage). 90% interval of the
  model-minus-NDVI gap, resampling whole fields: +0.30 to +0.51.
- **Scores:** rank-scaled to 0-1 over all validation and test photos (`to_unit`). 1.00 means "the
  most suspicious photo in the set", **not** "100% sure". Ranking is all the planner needs, and both
  scorers are scaled the same way, so the comparison is fair.

### 4.3 The metrics, in plain words

| Metric | Meaning | Model | NDVI | Random |
|---|---|---|---|---|
| **AUC** | Pick one stressed and one healthy plot at random: how often the stressed one gets the higher score. 0.5 = coin flip, 1.0 = perfect | **0.836** | 0.428 | 0.5 |
| **Precision in top 20%** | Of the 20% of plots the scorer ranks highest, the share that are truly stressed | **96.8%** | 36.7% | 60.7% |
| **Recall in top 20%** | Of all stressed plots, the share that land in the top 20% | **31.9%** | 12.1% | 20% |
| Max possible recall | With 60.7% of plots stressed, the top 20% can hold at most 33.0% of them | 33.0% | | |

So the model's top picks get 31.9% out of a possible 33.0%: nearly perfect at the top of the list.
We never quote "accuracy": with 61% of plots stressed, a model that says "stressed" to everything
would be 61% accurate and useless.

### 4.4 Speed
`scripts/time_model.py` times reading a photo + computing features + scoring, one photo at a time,
and writes `outputs/timing.txt`. On fake data in our test it was about 36 ms per photo and a 278 KB
model file, **but the number for the deck must come from T2's run on the real data on the demo
laptop.** Say exactly what was measured ("N ms per plot on a laptop CPU, model S KB"). Never claim
"real time on drones": we have not run it on embedded hardware.

## 5. The simulator (T1)

`kezek/sim.py`, `kezek/planners.py`, `kezek/fields.py`

- **Field:** 12 x 12 = 144 plots. `build_field(df, seed)` picks 144 random **test** images with
  that seed, so seed 7 always gives the same field. Plot names: rows A-L, columns 1-12 (e.g. C8).
- **Drones:** 3, all start at plot A1 (top-left), ids D1-D3.
- **Time:** ticks. Each tick a drone moves one plot (up/down/left/right) or works on verifying.
  Verifying takes **3 ticks** (`verify_ticks`, an assumption).
- **T_sweep:** how many ticks a full row-by-row sweep takes on that field (199 for seed 7).
  All times are shown as **% of T_sweep**, never minutes, because we did not model speeds or
  batteries. "Mission 133%" means 1.33 times as long as a full sweep.
- **Row sweep (baseline):** a snake path (row A left to right, row B right to left, ...) cut into
  three equal pieces, one per drone. This is what a pilot flies today.
- **Kezek (priority order):** each free drone picks the open, unclaimed plot with the highest
  **score / (1 + distance)**, ties broken by lower row, then lower column. Distance is in plot
  steps (Manhattan). "Likely stressed **and** close by" wins.
- **NDVI order:** the same planner fed with NDVI scores instead of the model's.
- **Claims:** before flying, a drone claims its plot; others skip claimed and verified plots, so
  no plot is checked twice (there is a test for this).
- **Early stop:** the mission ends when every plot is verified (or when every live drone asked
  for work and got none).

## 6. Coordination: how the "decentralised" part works

Each drone decides for itself, using the same rule, and tells the others what it claimed. There is
no boss in the air.

1. **"Which plot next?"** The best open plot by score / (1 + distance).
2. **"I've got this one."** It claims the plot; the others skip it.
3. It flies, verifies for 3 ticks, marks the plot verified, goes back to step 1.
4. **"I'm alive."** It sends a heartbeat. A drone silent for **5 ticks** (`heartbeat_timeout`) is
   declared lost; its claimed plot is released and the others continue.

| What breaks | Central-only (one boss on the ground) | Hybrid / Kezek |
|---|---|---|
| Ground link lost | Drones finish their current plot, then wait for orders that never come | Drones keep claiming plots between themselves |
| Drone 2 lost | (both modes) its claimed plot is released after 5 silent ticks; the others cover the rest | |

**In code:** `planners.choose()` returns `None` ("hold") when the link is down in central mode; the
shared `claimed` set in `sim.py` is the drones' claim messages; the heartbeat block in
`run_mission_full()` releases a lost drone's work.

**Honest limit:** in the simulator, "telling each other" is a shared list. It assumes drones always
hear each other: no radio range, no lost messages. Real drones would send these messages over a
mesh radio; the ESP32 boards show one real message type (the heartbeat).

## 7. The experiments

| | Question | How | Result |
|---|---|---|---|
| **E1** | Does AI order find stressed plots sooner? | 20 fields (seeds 0-19) x 3 orders. Metric **D25** = share of stressed plots verified by 25% of T_sweep | Kezek **31.8%**, sweep 23.4%, NDVI 16.8%; Kezek ahead on 19 of 20 fields |
| **E2** | Is the AI better than a formula? | AUC, precision and recall in the top 20%, on 1,729 test images from 124 held-out fields | AUC **0.836** vs 0.428; precision **96.8%** vs 36.7% |
| **E3** | Does the mission survive failures? | Same 20 fields; at 40% of the mission the ground link drops or Drone 2 is lost; measure stressed plots found by 100% of T_sweep | No event 94%; link loss central-only **54%**; link loss hybrid **94%**; drone loss 85% |

- **Perfect-knowledge ceiling:** if the drones knew every true answer (score = 1 for stressed),
  D25 would be **37.2%** (computed by the simulator on the Evidence page). Kezek reaches about
  85% of the best possible. The ceiling is not 100% because drones still have to fly and verify.
- **Why the sweep finishes first:** it flies the shortest path. Kezek jumps to urgent plots, so
  covering every plot takes about 130% of a sweep. Finding problems early is the point.
- **Demo field, seed 7:** closest to the median. At the 25% pause: sweep **20/86**, Kezek **27/86**.
  Link lost, by 100%: central-only 46/86, hybrid 82/86.
- **Files:** `outputs/e1_<commit>_seeds0-19.csv`, `..._curves.csv`, `e3_...csv`, `e2_<commit>.csv`.
  The commit in the name ties every number to the exact code version.

## 8. The app (T3)

`streamlit run app/app.py`. Structure:

| File | Role |
|---|---|
| `app/app.py` | Navigation (the top bar), logo and page list |
| `app/common.py` | Shared: loads `scores.csv`, builds fields, draws maps, reads result files, colours, hardware link |
| `app/views/*.py` | One file per page, each with a `render()` function |
| `app/templates.yaml` | Every farmer-facing sentence, Russian and English |
| `.streamlit/config.toml` | The colour theme |

How a number reaches the screen: `scores.csv` -> `build_field(seed)` -> `run_pair()` (two
simulated missions) -> `MissionResult` (positions per tick, verified plots, events) -> drawn by
`draw_frame()` (Mission control), `build_figure()` (twin) or `farm_map()` (farmer dashboard).
Experiment numbers are read from `outputs/` by `headline_numbers()`. Nothing is typed in by hand.

**Farmer dashboard logic:** a plot is "confirmed stress" once a drone verified it and it is truly
stressed; "likely stress" = not yet checked and among the AI's top 30; the problem type (drying out,
weeds, nutrients, water) is the largest class in that photo's mask (from `scores_detail.csv`),
shown **only after** a drone verified the plot, so the app never reveals answers early.

**Digital twin:** a live software copy of the field, drones, ground station and radio links, built
from the same `MissionResult`. Blue lines = ground link; dotted green lines = drone-to-drone claim
sharing (hybrid only); drones drop lower while verifying and turn grey when lost.

## 9. Hardware (two ESP32 boards)

See `docs/HARDWARE.md`. Short version: the ESP32-E (drone board) sends a heartbeat 5 times a second
over ESP-NOW radio to the ESP32 DevKit (ground board) on USB. `kezek/hardware.py` reads it. Unplug
the drone board: the app marks Drone 2 lost at that moment. Press BOOT on the ground board: the
ground link is cut. The drone board's LED lights while simulated Drone 2 is verifying.

## 10. Answers we already worked out together

- **Why only 5 (or 10, 20) plots in the report?** The report is a to-do list for a person who can
  walk to a handful of plots today. A list of 144 is the whole field again.
- **Why aren't the photos on GitHub?** The dataset licence forbids posting them, and thousands of
  images would bloat the repo. Code is on GitHub; data travels by USB stick.
- **What does "AI score 1.00" mean?** The highest-ranked photo in the set, not 100% certainty.
- **Why do both panels end at 88/88 or 86/86?** At the end every drone has checked everything.
  The comparison that matters is at the 25% pause.
- **Mission 133%?** Kezek needs about 1.33 sweeps to check every plot, because it jumps around.

## 11. Glossary

| Term | Meaning |
|---|---|
| Plot / cell | One square of the 12 x 12 field = one aerial photo |
| Stressed | A problem class covers at least 5% of the photo |
| NDVI | Greenness index from near-infrared and red light |
| AUC | Ranking quality, 0.5 = random, 1 = perfect |
| D25 | Share of stressed plots verified by 25% of a sweep's time |
| T_sweep | Ticks a row sweep needs on that field; 100% mission time |
| Held-out | Never used in training or tuning |
| Heartbeat | A periodic "I'm alive" message; silence = lost |
| Central-only | Drones obey the ground station only |
| Hybrid | Drones obey the ground station and coordinate themselves when it is gone |
| Digital twin | A live software copy of a real system |
| ESP-NOW | A simple radio protocol between ESP32 boards, no Wi-Fi router needed |
| Commit | A saved version of the code; its short hash is in every result file name |
