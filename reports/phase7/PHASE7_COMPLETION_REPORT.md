# Phase 7 Completion Report

## External validation

Later-offset ChEMBL IC50 candidates: 500
Candidates overlapping canonical SMILES: 500
Novel unseen-scaffold candidates: 0
No external metrics are reported.

## GNNExplainer

GNNExplainer remains unavailable. Exact NumPy/PyG negative-stride blocker is documented.

## Target-specific conformal

Fully available cohorts: 0
Partial 90%-only cohorts: 0
Insufficient calibration cohorts: 13
Finite-sample calibration minima: 9 observations for 90%, 19 observations for 95%.
The exact Phase 6 scaffold split is reused; no replacement calibration split is generated.

## Ames calibration

RF and XGBoost raw, Platt and isotonic results are saved under `models/phase7/calibration`.
Calibration uses validation data only; test data was not used.

## Remaining limitations

- Independent external data blocked
- GNN explanations blocked
- GCN/GAT/ChemBERTa calibration pending
- Small target cohorts lack conformal calibration samples
