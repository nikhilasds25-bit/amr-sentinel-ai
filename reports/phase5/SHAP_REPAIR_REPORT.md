# SHAP Repair Report

## Validation result

The repaired experiment used a 100-compound training/validation background and `shap.TreeExplainer`
with `feature_perturbation="interventional"` and `check_additivity=True`.

- Ames Random Forest: finite values and binary output shape passed.
- Ames XGBoost: finite values and binary output shape passed.
- Regression SHAP was not enabled for heterogeneous pooled protein-target IC50.

The API exposes Ames local/global SHAP where validated. It does not invent local IC50 explanations.

Morgan fingerprints are mapped to atom environments through RDKit `bitInfo` only for local explanations.
