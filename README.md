# Kezek: find sick fields early, and prove they were fixed

Kezek (кезек, Kyrgyz for "turn" or "queue") is for companies that own or contract farmland and lose
money when a field fails: sugar factories, cotton clusters, food processors and agroholdings, and
later banks and insurers that finance farms. Farmers get the alerts for free.

**How it works (v3): screen, check, fix, prove.**

1. **Screen:** a satellite check flags the 10-20% of farms that look wrong.
2. **Check:** the company's own agronomists fly Kezek drones over flagged farms only; a small AI model
   decides which plots to check first, and the drones keep coordinating if the ground link drops.
3. **Fix:** the farmer gets an alert (where, what, what to do) and treats the spot.
4. **Prove:** a second flight shows the fix worked; plots still sick after two treatments go to a sprayer.

Price (assumption, to test in interviews): $5 per hectare per season, drones included.

**Measured in simulation on 20 fields built from held-out aerial images** (Agriculture-Vision, US
farms; the model is not yet trained on Central Asian fields):

| | Result | Baseline |
|---|---|---|
| E1: stressed plots found in the first 25% of the mission | **31.8%** | row sweep 23.4%, NDVI order 16.8% |
| E2: ranking quality on held-out test fields (AUC) | **0.836** | NDVI formula 0.428 |
| E2: share of the model's top-20% picks that are truly stressed | **96.8%** | NDVI 36.7% |
| E3: stressed plots found after the ground link drops at 40% | **94%** (hybrid) | 54% (central-only) |

## Run it (Windows PowerShell, from the project folder)

```
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q
streamlit run app/app.py
```

macOS/Linux: `source .venv/bin/activate` instead of the second line.

The app works without the dataset (it shows clearly labelled FAKE scores). For the real demo, copy
T2's result files into `outputs/` by USB stick: `scores.csv`, `scores_detail.csv`, the `thumbs/`
folder, `e2_*.csv`, `e2_report_*.md`, `timing.txt` and the v3 files `v2_v3_compare.csv`,
`e4_summary.csv` and `satellite_screen.csv`. Then run `python scripts/run_e1.py` and
`python scripts/run_e3.py` so the Evidence page uses the v3 scores. They are never committed (dataset licence).

## The app

| Page | What it shows |
|---|---|
| Overview | A full-screen video of the drone hovering; **See it in action** opens Mission control and starts the demo. Below: why Kezek, the three measured numbers, how it works |
| How it works | A 78-second 3D film: survey, scoring, three drones sharing the work, link and drone loss, the farmer's report, then a zoom into one drone showing how the software and hardware connect |
| Mission control | Row sweep vs Kezek on the same field; ground-link loss; drone loss; **Fix and prove (v3)**: treated plots are flown again and proven fixed |
| Digital twin | The field, drones, ground station and radio links in 3D, with a plot inspector |
| The drone | An interactive 3D model of a Kezek drone, the parts it carries, and how it would connect |
| Farmer dashboard | Map, to-do list, problem types, printable report (Russian / English). Being rebuilt as the **buyer dashboard** in v3 |
| Evidence | E1-E3, read from `outputs/` |
| The AI model | Features, training, ROC curve, score histogram, speed |
| Hardware link | Two ESP32 boards: a real radio heartbeat inside the simulation |
| Business case | Cost calculator, competitors, scale scenario, roadmap |
| Limits and sources | Real vs simulated, assumptions, licence, sources |

## Repository map

| Path | Owner | What |
|---|---|---|
| `kezek/sim.py`, `planners.py`, `metrics.py`, `fields.py`, `scenarios.py` | T1 | Simulator (with the v3 proof-of-fix pass), planners (with the v3 farm visit planner), D25, field builder, demo scenarios |
| `kezek/visits.py` | T1 | v3: the agronomist's days across farms, and a demo portfolio of farms |
| `kezek/data.py`, `features.py`, `model.py`, `build.py` | T2 | Dataset reader, 15 features, model and metrics |
| `kezek/hardware.py`, `firmware/` | T1 | ESP32 protocol, serial bridge, Arduino sketches |
| `app/` | T3 | Streamlit app (`app.py` + `views/` + `common.py`), texts in `templates.yaml`; `assets/` (3D drone model, bundled three.js), `static/` (hero video, logo, Golos Text font) |
| `tools/hero/` | T3 | How the hero video was made (a 3D render plus a painted background; no photos) |
| `scripts/` | T1, T2 | `run_e1.py`, `run_e3.py`, `run_v3_compare.py` (v2 vs v3 model), `run_demo.py`, `make_scores.py`, `time_model.py`, ... |
| `config.yaml` | all | Every assumption, tagged measured / cited / assumption |
| `docs/` | all | Guides: start with `docs/GUIDE.md` |

## v3 status

| Part | Status |
|---|---|
| Proof-of-fix flights, Fix and prove in Mission control, farm visit planner, sprayer trips (T1) | Built and tested |
| Soil-robust v3 model, lighter-soil test E4, simulated satellite screen (T2) | Next |
| Buyer dashboard, v3 business page and texts (T3) | Next |
| Interviews, letter of interest, deck (Business) | Next |

## Guides

- `T1_PLAYBOOK.md`: the simulator and planners, including what v3 added and how the app calls it
- `docs/GUIDE.md`: how everything works (AI, simulation, coordination, calculations, code)
- `docs/APP_TOUR.md`: every page and button, and how to explain it on stage
- `docs/PITCH_AND_QA.md`: the pitch, the demo script, hard questions with answers
- `docs/HACKATHON_PREP.md`: checklist to the event, demo video, packing list
- `docs/HARDWARE.md`: ESP32 set-up, and how real drones would connect
- `docs/BUSINESS.md`: who pays, competitors, scaling
- `docs/BRAND.md`: the logo and our colours, for the deck and the poster
- `docs/MODEL_CARD.md`, `docs/E2_REPORT.md`, `docs/DATA_LICENSE.md`: T2's model documentation

## Reproduce the numbers

```
python scripts/make_scores.py --data data/av2017   # T2: needs the dataset (bash scripts/download_data.sh)
python scripts/time_model.py --data data/av2017    # T2: ms per plot and model size -> outputs/timing.txt
python scripts/run_e1.py                           # E1
python scripts/run_e3.py                           # E3
python scripts/run_v3_compare.py                   # v2 vs v3 model (needs T2's score_model_v3 column)
```

Data: Agriculture-Vision (Chiu et al., CVPR 2020), non-commercial research use only. No images,
scores or model files are in this repository.
