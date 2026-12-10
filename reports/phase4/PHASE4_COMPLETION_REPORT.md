# Phase 4 Completion Report

## Implemented

- Independent IC50 and Ames dataset audits
- TDC Ames canonical-SMILES, duplicate, contradiction and scaffold audit
- 5,000-row ChEMBL protein-target IC50 data audit
- Deterministic 70/15/15 Bemis-Murcko scaffold manifests
- Shared test IDs for RF, XGBoost, GCN and GAT
- Shared molecular graph preprocessing
- CPU GCN and GAT training
- RF and XGBoost retraining on Phase 4 splits
- Model registry expansion
- Independent Ames/IC50 prediction aliases
- Model comparison reports and tables
- Phase 4 frontend model selection
- SHAP failure documentation and safe unavailable status

## Actual dataset counts

- Ames raw TDC rows: 7,278
- Ames split rows: 6,729 after canonical deduplication
- Ames train/validation/test: 5,110 / 839 / 780
- IC50 raw curated rows: 5,000
- IC50 split rows: 4,861 exact supported pIC50 rows in the split
- IC50 train/validation/test: 3,497 / 615 / 749
- IC50 targets: 319
- IC50 assays: 707

## Ames test metrics

| Model | ROC-AUC | PR-AUC | Accuracy | F1 | Sensitivity | Specificity |
|---|---:|---:|---:|---:|---:|---:|
| Random Forest | 0.8470044349 | 0.8554443648 | 0.7692307692 | 0.7826086957 | 0.7826086957 | 0.7540983607 |
| XGBoost | 0.8189296745 | 0.8273352122 | 0.7320512821 | 0.7416563659 | 0.7246376812 | 0.7404371585 |
| GCN | 0.8077928249 | 0.8152438328 | 0.7307692308 | 0.7602739726 | 0.8043478261 | 0.6475409836 |
| GAT | 0.8352538212 | 0.8314095888 | 0.7512820513 | 0.7825112108 | 0.8429951691 | 0.6475409836 |

## Protein-target IC50 test metrics

| Model | MAE | RMSE | R² | Pearson | Spearman |
|---|---:|---:|---:|---:|---:|
| Random Forest | 0.9258256085 | 1.1541353188 | 0.4748474264 | 0.6909014084 | 0.6558174653 |
| XGBoost | 0.9699386073 | 1.1984815661 | 0.4337153988 | 0.6628908135 | 0.6167008329 |
| GCN | 1.1164093636 | 1.3779260658 | 0.2514447230 | 0.5179527097 | 0.4948404278 |
| GAT | 1.1209150180 | 1.3842178319 | 0.2445931402 | 0.5113773747 | 0.4779131545 |

This IC50 comparison is explicitly exploratory across heterogeneous protein-target and assay contexts. It must not be interpreted as antibacterial IC50 or MIC performance.

## Leakage validation

- Ames train/validation/test scaffold overlap: 0 / 0 / 0
- Ames compound overlap: 0 across all partition pairs
- IC50 train/validation/test scaffold overlap: 0 / 0 / 0
- IC50 compound overlap: 0 across all partition pairs
- Missing sample IDs: 0
- Validation status: passed

The previous Ames-only NPZ split was archived and is not used for Phase 4. It did not contain validation partition or sufficient split provenance.

## Explainability

SHAP numerical validation did not pass for the installed TreeExplainer/RF combination, so the API returns an explicit unavailable explanation status instead of unstable values.
GNN graph-native explanation remains not implemented. GCN and GAT prediction responses explicitly return `not_implemented` with a reason.

## Runtime

- Python: 3.13.7
- PyTorch: 2.13.0+cpu
- PyTorch Geometric: 2.8.0.post1
- CUDA: unavailable
- GNN device: CPU
- GNN seed: 42
- Batch size: 64
- Maximum epochs: 20
- Early stopping patience: 5

## Artifacts

- [Ames split](/D:/Projects/AMR_Sentinel_AI/data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv)
- [IC50 split](/D:/Projects/AMR_Sentinel_AI/data/splits/phase4/IC50_SCAFFOLD_SPLIT_V2.csv)
- [Split validation](/D:/Projects/AMR_Sentinel_AI/data/splits/phase4/SPLIT_VALIDATION_REPORT.json)
- [IC50 audit](/D:/Projects/AMR_Sentinel_AI/reports/phase4/IC50_DATA_AUDIT.md)
- [Ames/IC50 comparison](/D:/Projects/AMR_Sentinel_AI/reports/phase4/ML_VS_GNN_COMPARISON.md)
- [SHAP report](/D:/Projects/AMR_Sentinel_AI/reports/phase4/SHAP_VALIDATION_REPORT.md)
- [GCN report](/D:/Projects/AMR_Sentinel_AI/reports/phase4/GCN_TRAINING_REPORT.md)
- [GAT report](/D:/Projects/AMR_Sentinel_AI/reports/phase4/GAT_TRAINING_REPORT.md)
- [Phase 4 GNN report](/D:/Projects/AMR_Sentinel_AI/models/phase4/PHASE4_GNN_REPORT.json)
- [Model registry](/D:/Projects/AMR_Sentinel_AI/models/model_registry.json)

## Tests

- Backend pytest: 14 passed
- Frontend production build: passed
- GNN model loading and alias inference: passed
- Split leakage and overlap tests: passed
- Graph feature dimensions: passed
- GNN explanation status: explicitly unavailable/not implemented
