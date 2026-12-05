# T2: data and model, how to run

```bash
pip install numpy pandas pillow scikit-learn joblib pyyaml   # already in setup step 4
bash scripts/download_data.sh            # 1.88 GB, 2017 release + split file + Terms PDF
python scripts/inspect_data.py data/av2017   # CHECK: folders, classes, splits look right
python -m kezek.build --data data/av2017           # read images -> outputs/table.csv.gz + thumbs (~3 min)
python scripts/make_scores.py                      # model -> E2 -> scores.csv (~30 s)
python scripts/time_model.py --data data/av2017    # ms per crop, model size
```

### v3 (Dec 5, 2026): run in this order
```bash
python -m kezek.build --data data/av2017                       # features table incl. v3 columns
python scripts/make_scores.py                                  # v2 + v3 -> scores.csv, v2_v3_compare.csv
python scripts/run_e4.py --data data/av2017                    # E4 lighter soil -> e4_*.csv, docs/E4_REPORT.md
python scripts/make_satellite.py --data data/av2017            # satellite_flag + satellite_screen.csv
```
Short sessions (3-minute limit): `python -m kezek.build --data data/av2017 --part 0 --nparts 3`
(then parts 1 and 2), then `--merge`. `run_e4.py --stage features` needs no scikit-learn;
`--stage score` does. If `make_scores.py` is rerun, rerun `make_satellite.py` after it
(or the flags are merged in automatically from `outputs/satellite_flags.csv`).
No AWS CLI? The download script falls back to `curl` on the same public bucket.

Test without the real data (takes ~10 s):
```bash
python scripts/make_fake_data.py data/fake challenge
python scripts/make_scores.py --data data/fake --rebuild
```

## Files
| File | What |
|---|---|
| `kezek/data.py` | finds images/masks/labels in any of the known layouts, labels, field split (asserts no leak) |
| `kezek/features.py` | the 15 v2 features + v3 plant-only, plant_cover and SAVI; `lighten_soil` for E4; cuts field-scale images into 512 px crops if needed |
| `scripts/run_e4.py` | E4: brighten soil x1.3, score v2/v3/NDVI, AUC drop, report |
| `scripts/make_satellite.py` | simulated 10 m satellite screen, `satellite_flag`, screen recall |
| `kezek/model.py` | `FEATURES_V2`, `FEATURES_V3`, `add_relative` (field-relative), NDVI variants, HistGradientBoosting, tuning, seed spread, AUC, top-20% recall |
| `kezek/build.py` | reads every image once -> features table + test thumbnails (no scikit-learn needed; `--part i --nparts n` then `--merge` to split the work) |
| `scripts/make_scores.py` | model, E2, writes the contract files |
| `config.yaml` (`t2:` section) | every T2 assumption, tagged |

## Outputs (contract, section 10)
- `outputs/scores.csv`: image_id, field_id, split, label, score_ndvi, score_model, score_model_v3, satellite_flag (val + test rows; scores rank-scaled 0-1; satellite_flag is simulated from aerial images)
- `outputs/v2_v3_compare.csv`: test AUC, top-20% recall and precision for NDVI, v2, v3
- `outputs/e4_results.csv`, `outputs/e4_summary.csv`, `docs/E4_REPORT.md`: E4 lighter-soil test
- `outputs/satellite_flags.csv`, `outputs/satellite_screen.csv`: simulated satellite screen and its recall
- `outputs/thumbs/<image_id>.png`: 128 px, every test image
- `outputs/e2_<commit>.csv`: AUC + top-20% recall, NDVI vs model, test
- `outputs/e2_report_<commit>.md`: the standup summary, kill-criterion verdict, leakage alarms
- extra, not in the contract: `scores_detail.csv` (per-class shares, so T3/Biz can pick "dry" vs "weeds" text)

## Notes for the team
- **T1:** use `score_model_v3` for the v3 re-run of E1-E3 (`score_model` is v2). Build fields from rows where `split == "test"`. Scores are rank-scaled for both scorers so your `score / (1 + dist)` rule treats them the same way.
- **T3:** thumbnails exist for test rows only. `scores_detail.csv` has `share_drydown`, `share_weed_cluster`, ... for choosing the action template.
- **Biz:** read `DATA_LICENSE.md`: non-commercial research only, so the pitch must say the paid product is retrained on local imagery.
