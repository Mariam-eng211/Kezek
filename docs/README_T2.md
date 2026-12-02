# T2: data and model, how to run

```bash
pip install numpy pandas pillow scikit-learn joblib pyyaml   # already in setup step 4
bash scripts/download_data.sh            # 1.88 GB, 2017 release + split file + Terms PDF
python scripts/inspect_data.py data/av2017   # CHECK: folders, classes, splits look right
python -m kezek.build --data data/av2017           # read images -> outputs/table.csv.gz + thumbs (~3 min)
python scripts/make_scores.py                      # model -> E2 -> scores.csv (~30 s)
python scripts/time_model.py --data data/av2017    # ms per crop, model size
```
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
| `kezek/features.py` | the 15 features from the playbook; cuts field-scale images into 512 px crops if needed |
| `kezek/model.py` | NDVI variants, HistGradientBoosting, tuning, seed spread, AUC, top-20% recall |
| `kezek/build.py` | reads every image once -> features table + test thumbnails (no scikit-learn needed; `--part i --nparts n` then `--merge` to split the work) |
| `scripts/make_scores.py` | model, E2, writes the contract files |
| `config.yaml` (`t2:` section) | every T2 assumption, tagged |

## Outputs (contract, section 10)
- `outputs/scores.csv`: image_id, field_id, split, label, score_ndvi, score_model (val + test rows; both scores rank-scaled 0-1)
- `outputs/thumbs/<image_id>.png`: 128 px, every test image
- `outputs/e2_<commit>.csv`: AUC + top-20% recall, NDVI vs model, test
- `outputs/e2_report_<commit>.md`: the standup summary, kill-criterion verdict, leakage alarms
- extra, not in the contract: `scores_detail.csv` (per-class shares, so T3/Biz can pick "dry" vs "weeds" text)

## Notes for the team
- **T1:** build fields from rows where `split == "test"`. Scores are rank-scaled for both scorers so your `score / (1 + dist)` rule treats them the same way.
- **T3:** thumbnails exist for test rows only. `scores_detail.csv` has `share_drydown`, `share_weed_cluster`, ... for choosing the action template.
- **Biz:** read `DATA_LICENSE.md`: non-commercial research only, so the pitch must say the paid product is retrained on local imagery.
