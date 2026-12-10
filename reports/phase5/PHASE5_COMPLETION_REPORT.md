# Phase 5 Completion Report

## Actual work completed

- Audited the 5,000-row curated ChEMBL protein-target IC50 export and Ames benchmark.
- Generated target/assay cohort eligibility: 37 eligible targets and 270 insufficient targets using documented minimums.
- Added Phase 5 similarity, applicability-domain and reliability API routes.
- Added frozen ChemBERTa embeddings and downstream baselines for Ames and pooled protein-target IC50.
- Repaired and exposed Ames Random Forest/XGBoost SHAP validation experiments.
- Added graph-attribution unavailable/not-implemented responses rather than fabricated GNN explanations.
- Added a Phase 5 React scientific workspace.
- Preserved the existing Chemical Lab and Phase 1-4 prediction endpoints.

## Dataset hashes

- Ames raw TDC SHA-256: `f4a0b36b82c0a7dd03306d6a1b0b455cb28d1784fba87603baba2b7151b0a66e`
- ChEMBL curated IC50 SHA-256: `9be1cc8846ed3e17433f2666caa710062d16ad715c3cf75647e04323b71c0295`

## Actual sample counts

- Ames test: 780
- Ames train plus validation: 5,949
- Pooled IC50 test: 749
- Pooled IC50 train plus validation: 4,112
- Eligible target-specific cohorts: 37
- Insufficient target cohorts: 270

## ChemBERTa

- Checkpoint: `DeepChem/ChemBERTa-77M-MTR`
- Frozen embeddings, mean pooling, 384 dimensions
- Fine-tuning: not performed
- Device: CPU
- Ames ROC-AUC: 0.829502
- Ames PR-AUC: 0.846823
- Ames accuracy: 0.760256
- Ames F1: 0.764780
- IC50 MAE: 1.030509
- IC50 RMSE: 1.290914
- IC50 R²: 0.342998

The checkpoint license and complete pretraining dataset overlap require model-card terms review before commercial claims.

## Explainability

Random Forest and XGBoost Ames SHAP experiments passed finite-value and additivity-enabled shape checks with a training/validation background.
Protein-target IC50 SHAP remains unavailable. GNN graph attribution remains unavailable pending GNNExplainer or Integrated Gradients perturbation validation.

## External validation

External validation is blocked. No independent method-compatible Ames or protein-target IC50 dataset passed acquisition,
assay compatibility, provenance and compound/scaffold-overlap review. Internal scaffold test sets are not reported as external validation.

## Target-specific modelling

Target eligibility is implemented and 37 cohorts are eligible under the documented rule. Independent target-specific RF/XGBoost/GCN/GAT models were not trained in this run.
Target-specific prediction endpoints explicitly return unavailable until such a cohort has a validated split and artifact.

## Remaining limitations

- Conformal prediction intervals and calibrated classification are not yet fitted.
- Cross-model ensemble disagreement is not yet quantified.
- GNN atom/bond explanations are not implemented.
- Target-specific GNN and RF/XGBoost training remains pending.
- External validation is blocked.
- The pooled protein-target IC50 model remains exploratory and must not be interpreted as antibacterial IC50 or MIC.

## Verification

- Backend tests and frontend build status are recorded by the final test run.
- Hardware: CPU-only runtime for the completed frozen ChemBERTa and GNN work.
- CUDA: unavailable.

See [MODEL_COMPARISON.csv](/D:/Projects/AMR_Sentinel_AI/reports/phase5/MODEL_COMPARISON.csv).
