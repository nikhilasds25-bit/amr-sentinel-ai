# GNN Explainability Report

GCN and GAT predictions are available, but graph-native explanations are not reported because no GNNExplainer or
Integrated Gradients attribution has passed atom/bond perturbation validation.

The API returns `status: unavailable` or `not_implemented` rather than labeling unvalidated graph attribution as SHAP.
