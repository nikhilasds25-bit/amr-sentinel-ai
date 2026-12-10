# Phase 6 Completion Report

## Actual work completed

- Audited assay-compatible protein-target cohorts.
- Trained 13 eligible target-specific assay cohorts.
- Trained RF, XGBoost, GCN and GAT for every completed eligible cohort.
- Implemented Ames validation-only calibration for RF and XGBoost.
- Implemented pooled pIC50 scaffold split-conformal intervals.
- Added target, calibration, conformal, GNN explanation, external, reliability and model-comparison API routes.
- Added a Phase 6 React research validation workspace.
- Attempted GNNExplainer and recorded the exact runtime blocker.
- Reported external validation as blocked.

## Hardware

- Python 3.13.7
- PyTorch 2.13.0+cpu
- CUDA unavailable
- CPU fallback used

## Actual conformal test counts

- Train: 3296
- Validation: 423
- Calibration: 392
- Test: 750
- 90% coverage: 0.932000
- 95% coverage: 0.954667

## Remaining limitations

- GNNExplainer perturbation validation failed due to runtime incompatibility.
- External Ames and protein-target IC50 validation remains blocked.
- GCN/GAT/ChemBERTa calibration remains pending.
- Target-specific conformal intervals remain pending.
- Target-specific predictions are not antibacterial MIC or growth-inhibition IC50.
