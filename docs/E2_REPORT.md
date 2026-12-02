# E2 report (commit nogit)

- Data: `data/av2017`
- Classes on disk: double_plant, drydown, endrow, nutrient_deficiency, planter_skip, storm_damage, water, waterway, weed_cluster
- Label: 1 if any of drydown, nutrient_deficiency, weed_cluster, water covers >= 5% of the valid area (assumption)
- Split: official train / val / test. Field overlap check passed.

| Set | Images | Fields | Stressed share |
|---|---|---|---|
| train | 4285 | 355 | 62.6% |
| val | 1960 | 123 | 65.3% |
| test | 1729 | 124 | 60.7% |

## Validation (used for every choice)

NDVI variants, validation AUC: neg_ndvi 0.420, pos_ndvi 0.580, field_dev 0.531 -> **pos_ndvi**
Best settings: {'learning_rate': 0.1, 'max_leaf_nodes': 15, 'l2_regularization': 1.0}
Validation AUC: model 0.835, NDVI 0.580, gap +0.254
5-seed model AUCs: 0.829, 0.846, 0.840, 0.835, 0.829 (spread 0.017)
Field-bootstrap 90% interval of the gap: +0.141 to +0.368
**Kill criterion (gap must exceed the seed spread): passed**

## Test (held-out fields, touched once)

| Scorer | AUC | Recall in top 20% | Precision in top 20% |
|---|---|---|---|
| NDVI (pos_ndvi) | 0.428 | 12.1% | 36.7% |
| Model (HistGradientBoosting) | 0.836 | 31.9% | 96.8% |

Stressed share on test is 60.7%, so recall in the top 20% cannot exceed 33.0%; random ordering would give 20.0% recall and 60.7% precision.

Test AUC gap, field-bootstrap 90% interval: +0.295 to +0.510
Leakage alarms: none

Scores in scores.csv are rank-scaled to 0-1 over val+test (higher = check first), for both scorers, so T1's distance trade-off treats them alike.
