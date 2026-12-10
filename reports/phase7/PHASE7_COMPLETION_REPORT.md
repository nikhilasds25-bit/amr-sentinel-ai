# Phase 7 Completion Report

## External validation

Later-offset ChEMBL IC50 candidates: 500
Candidates overlapping canonical SMILES: 500
Novel unseen-scaffold candidates: 0
No external metrics are reported.

## GNNExplainer

GNNExplainer remains unavailable. Exact NumPy/PyG negative-stride blocker is documented.

## Target-specific conformal

Available cohorts: 1
Insufficient calibration cohorts: 12

## Ames calibration

RF and XGBoost raw, Platt and isotonic results are saved under `models/phase7/calibration`.
Calibration uses validation data only; test data was not used.

## Remaining limitations

- Independent external data blocked
- GNN explanations blocked
- GCN/GAT/ChemBERTa calibration pending
- Small target cohorts lack conformal calibration samples
