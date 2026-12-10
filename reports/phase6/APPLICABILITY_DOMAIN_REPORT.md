# Phase 6 Applicability Domain Report

The Phase 6 reliability endpoint derives the nearest-training Morgan/Tanimoto similarity and thresholds from the
training-partition distribution: 5th percentile for OUT_OF_DOMAIN and 25th percentile for BORDERLINE.

The status is returned as IN_DOMAIN, BORDERLINE or OUT_OF_DOMAIN. Target-specific predictions additionally report
INSUFFICIENT_DATA or MODEL_UNAVAILABLE when no validated cohort or artifact exists.
