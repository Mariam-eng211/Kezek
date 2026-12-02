# Kezek model card (T2)

Numbers below are copied from `outputs/e2_report_nogit.md`, `outputs/e2_nogit.csv` and
`outputs/timing.txt` (run of Dec 2, 2026). If you rerun, recopy them from those files.

## What it does
Scores one 512 x 512 aerial crop (RGB + near-infrared) for "check this cell first".
Output: 0-1, higher = more likely stressed. It is a hint for where a drone looks first, not a diagnosis.

## Data
- Agriculture-Vision, 2020 paper release, 2017 data (`data2017_miniscale.tar.gz`, 1.88 GB).
  Aerial imagery of US farmland from cameras on aircraft, NIR + RGB, ~10-20 cm/pixel. **Not satellite.**
- Terms: non-commercial research only, may not be posted publicly. See `DATA_LICENSE.md`.
- Cite: Chiu et al., "Agriculture-Vision: A Large Aerial Image Database for Agricultural Pattern
  Analysis", CVPR 2020.

## Label rule (assumption, in config.yaml)
Valid area = inside the field boundary and the valid mask; crops under 50% valid are skipped.
Label 1 if any of drydown, nutrient deficiency, weed cluster or water covers >= 5% of the valid area.
In the 2017 data, crops with >= 5% of each class (train): drydown 46.2%, weed cluster 15.9%,
water 0.5%, nutrient deficiency 0.0%. **So in practice the label means "drydown or weeds".**
Stressed share: train 62.6%, val 65.3%, test 60.7%.

## Split
Official 2017 split, which is by **field ID**: train 4,285 crops / 355 fields, val 1,960 / 123,
test 1,729 / 124 (after dropping crops under 50% valid). The 2017 release has test labels, so no
halving of val was needed. The script asserts that no field crosses sets.
Every choice (NDVI variant, model settings) was made on validation. Test was scored once.

## Scorers
- **NDVI baseline:** the best of -mean NDVI, +mean NDVI, and |mean NDVI - field median| on validation.
- **Model:** scikit-learn HistGradientBoostingClassifier on 15 features (per-band mean/std,
  NDVI percentiles, mean, std, low-NDVI share, green texture), class-balanced, small grid on validation.

Chosen settings: learning_rate 0.1, max_leaf_nodes 15, l2_regularization 1.0.

## E2 results (test: 1,729 crops, 124 held-out fields, 60.7% stressed)
| Scorer | AUC | Recall in top 20% | Precision in top 20% |
|---|---|---|---|
| NDVI (+mean NDVI, best on val) | 0.428 | 12.1% | 36.7% |
| Model | 0.836 | 31.9% | 96.8% |
| Random order (reference) | 0.500 | 20.0% | 60.7% |

- Because 60.7% of test crops are stressed, recall in the top 20% cannot exceed 33.0%.
  Precision is the clearer number: 97% of the model's top-20% crops are truly stressed.
- Validation: model 0.835, NDVI 0.580. Five seeds: 0.829-0.846 (spread 0.017), so the
  kill criterion passed. Field-bootstrap 90% interval of the AUC gap: +0.14 to +0.37 (val),
  +0.30 to +0.51 (test).
- Test is close to validation (0.836 vs 0.835) and below 0.95: no leakage alarm.
- **NDVI is unstable:** "+NDVI" was best on validation (0.580) but scored 0.428 on test,
  worse than random. No fixed NDVI direction works across fields, which is the reason for a
  learned model. Say this if a judge asks why the baseline is so weak.

## Speed and size
About 26 ms per 512 px crop: 24.7 ms to read the image and compute features (one core, Linux VM
on a MacBook Air) plus 1.5 ms for the model. Model file 194 KB.

## Limits
- US fields, 2017 imagery. **Untested on Kyrgyz crops, fields or cameras.**
- Detects drydown and weeds; nutrient deficiency and water are too rare in this data to claim.
- Labels are human-drawn patches; the 5% threshold is our assumption.
- Image-level score only: it does not draw where the problem is inside the crop.
- In Kezek the drones are simulated; nothing here was flown.
- Cannot be used commercially as is (dataset terms). A real product needs local imagery.
