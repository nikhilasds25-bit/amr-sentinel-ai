# Finite-Sample Conformal Audit — Phase 7

## Correction

The earlier implementation used an interpolated empirical quantile and treated five calibration observations as sufficient for 90% and 95% intervals. That was not a valid finite-sample split-conformal order statistic. The earlier CHEMBL372 / CHEMBL764816 interval JSON has been moved to `models/phase7/conformal/archive_invalid_small_calibration/` and is not used by the API.

## Correct order statistic

For nominal coverage `c = 1 - alpha` and `n` calibration residuals, the finite-sample split-conformal threshold is the `k`-th sorted absolute residual, where `k = ceil((n + 1) * c)` (1-indexed). If `k > n`, the corresponding finite threshold does not exist and the interval must be reported unavailable rather than substituted with an interpolated quantile.

- 90% coverage: minimum `n = 9`.
- 95% coverage: minimum `n = 19`.

The implementation uses exact decimal arithmetic for the rank/threshold calculation to avoid floating-point rounding at the integer boundary.

## Split integrity

The conformal script now reads the exact Phase 6 target/organism/assay scaffold split file associated with each fitted target-specific model. It verifies target and assay IDs, duplicate canonical compounds, partition labels, scaffold disjointness and agreement with Phase 6 partition counts. It does not create a new split that could differ from the model's training split.

## Current result

All 13 target/assay cohorts have fewer than 9 calibration observations. Consequently, zero finite 90% intervals and zero finite 95% intervals are currently published. This is an honest `INSUFFICIENT_CALIBRATION` state, not a failed prediction model.

Even with enough calibration observations, scaffold-based chemical splits can induce distribution shift and violate exchangeability. Coverage estimates on the small held-out test sets would be descriptive, not a guarantee under scaffold or assay shift. These intervals are research-only and are not clinical confidence bounds.
