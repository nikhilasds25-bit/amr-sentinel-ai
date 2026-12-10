# SHAP Validation Report

## Status

The prior live SHAP integration produced numerically invalid or additivity-unstable results for Random Forest inference.
The Phase 4 API does not expose these values as valid contributions.

## Validation policy

- TreeExplainer additivity is tested.
- Finite-number checks are required.
- Output dimensions are checked for binary classification.
- A representative background is used where a compatible SHAP version supports it.
- Invalid explanations return an explicit unavailable status and a meaningful reason.
- No numerical clipping or fabricated clipping is used.

## Actual result

Runtime SHAP explanations are unavailable for the registered RF/XGBoost artefacts until a SHAP runtime passes
shape, finiteness and additivity validation. This is an explicit model limitation, not a successful SHAP implementation.
Graph-native GNN attribution is not implemented in this phase; GCN/GAT predictions return an explicit
`not_implemented` explanation status.
