# Phase 7 Ames Calibration Report

Calibrators were fitted using the validation partition only. The test partition was not used for calibration.

## Random Forest

Raw: Brier 0.159342, log loss 0.489384, ECE 0.042872
Platt: Brier 0.165630, log loss 0.531797, ECE 0.089963
Isotonic: Brier 0.217473, log loss 3.289352, ECE 0.210016

## XGBoost

Raw: Brier 0.180834, log loss 0.543096, ECE 0.084598
Platt: Brier 0.175427, log loss 0.528678, ECE 0.056632
Isotonic: Brier 0.176165, log loss 0.832641, ECE 0.056428

GCN, GAT and ChemBERTa calibration remains pending until validation-sampled raw probability arrays are
registered as separate, leakage-audited calibration inputs.
