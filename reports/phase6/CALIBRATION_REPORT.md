# Phase 6 Ames Calibration Report

Calibration was fitted only on the 839-row Ames validation partition. The 780-row test partition was untouched
until final test evaluation.

## Random Forest

- Raw Brier: 0.159748
- Raw log loss: 0.530145
- Raw ECE: 0.029753
- Platt Brier: 0.159689
- Platt log loss: 0.489323
- Isotonic Brier: 0.162058

## XGBoost

- Raw Brier: 0.181569
- Raw log loss: 0.544809
- Raw ECE: 0.062216
- Platt Brier: 0.178206
- Platt log loss: 0.535819
- Isotonic Brier: 0.178211

GCN, GAT and frozen ChemBERTa calibration is pending a calibration-transform implementation with validation-only fitting.
Raw probabilities are not described as scientifically calibrated where these validations are absent.
