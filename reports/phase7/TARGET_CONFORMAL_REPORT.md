# Phase 7 Target-Specific Conformal Report

| target_id     | assay_id     | status                   |   calibration_count |   test_count | reason                                                                       |   train_count |   validation_count |   coverage_90 |   coverage_95 |   mean_width_90 |   mean_width_95 |   median_width_90 |   median_width_95 |
|:--------------|:-------------|:-------------------------|--------------------:|-------------:|:-----------------------------------------------------------------------------|--------------:|-------------------:|--------------:|--------------:|----------------:|----------------:|------------------:|------------------:|
| CHEMBL1907607 | CHEMBL650180 | INSUFFICIENT_CALIBRATION |                   1 |            5 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |
| CHEMBL2383    | CHEMBL666233 | INSUFFICIENT_CALIBRATION |                   1 |            3 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |
| CHEMBL280     | CHEMBL717016 | INSUFFICIENT_CALIBRATION |                   2 |           14 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |
| CHEMBL283     | CHEMBL709184 | INSUFFICIENT_CALIBRATION |                   2 |            5 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |
| CHEMBL2991    | CHEMBL666232 | INSUFFICIENT_CALIBRATION |                   1 |            3 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |
| CHEMBL3070    | CHEMBL698938 | INSUFFICIENT_CALIBRATION |                   1 |            5 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |
| CHEMBL321     | CHEMBL715225 | INSUFFICIENT_CALIBRATION |                   2 |           14 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |
| CHEMBL332     | CHEMBL714547 | INSUFFICIENT_CALIBRATION |                   2 |           14 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |
| CHEMBL338     | CHEMBL672120 | INSUFFICIENT_CALIBRATION |                   3 |            4 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |
| CHEMBL372     | CHEMBL763979 | INSUFFICIENT_CALIBRATION |                   3 |           13 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |
| CHEMBL372     | CHEMBL764816 | available                |                   5 |           10 | nan                                                                          |            18 |                  8 |             1 |             1 |         3.77256 |         4.15152 |           3.77256 |           4.15152 |
| CHEMBL3890    | CHEMBL802927 | INSUFFICIENT_CALIBRATION |                   1 |            5 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |
| CHEMBL4426    | CHEMBL760952 | INSUFFICIENT_CALIBRATION |                   1 |            5 | Fewer than 5 calibration observations; conformal quantile would be unstable. |           nan |                nan |           nan |           nan |       nan       |       nan       |         nan       |         nan       |

Only the target/assay cohort with at least five calibration observations receives conformal intervals.
All other cohorts are marked INSUFFICIENT_CALIBRATION and do not receive unstable quantiles.

One available cohort is CHEMBL372 / CHEMBL764816:
- 90% empirical coverage: 1.000
- 95% empirical coverage: 1.000
- Mean/median 90% width: 3.772556 pIC50
- Mean/median 95% width: 4.151519 pIC50

These values are not guaranteed coverage under scaffold or assay distribution shift.
