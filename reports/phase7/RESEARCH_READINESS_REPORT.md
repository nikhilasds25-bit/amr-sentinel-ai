# Phase 7 Research Readiness Report

## Ready

- Target-specific RF/XGBoost/GCN/GAT artifact registry
- Historical pooled heterogeneous conformal artifact is retained only for audit; its generic prediction endpoint is disabled
- Validation-only Ames RF/XGBoost calibration
- Applicability-domain, nearest-compound and target provenance endpoints
- Honest external-validation and GNN-explanation unavailable states

## Not ready

- Independent Ames external validation
- Independent non-overlapping protein-target IC50 external validation
- Validated GNN atom/bond explanation
- GCN/GAT/ChemBERTa calibrated probabilities
- Target-specific conformal intervals for small calibration cohorts (finite-sample thresholds: 9 for 90%, 19 for 95%)

All computational outputs remain predictions or validation statistics, not experimental measurements or clinical results.
