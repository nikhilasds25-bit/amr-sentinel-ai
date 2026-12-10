# GCN Training Report

## Runtime

- PyTorch: 2.13.0+cpu
- PyTorch Geometric: 2.8.0.post1
- Device: CPU-only
- CUDA: unavailable
- Seed: 42
- Requested epochs: 20
- Batch size: 64
- Early stopping: validation-loss patience 5

## Ames test performance

- ROC-AUC: 0.8077928248990258
- PR-AUC: 0.8152438328383347
- Accuracy: 0.7307692307692307
- Precision: 0.7207792207792207
- Recall: 0.8043478260869565
- F1: 0.7602739726027398
- Sensitivity: 0.8043478260869565
- Specificity: 0.6475409836065574

Confusion matrix: TN 237, FP 129, FN 81, TP 333.

## Exploratory protein-target pIC50 test performance

- MAE: 1.116409363565904
- RMSE: 1.3779260657887908
- R²: 0.251444723036513
- Pearson: 0.5179527097319135
- Spearman: 0.4948404277568256

These pIC50 metrics describe a heterogeneous exploratory protein-target cohort and are not antibacterial IC50 or MIC performance.

Artifacts: `models/phase4/phase4_ames_gcn.pt`, `models/phase4/phase4_ic50_gcn.pt`, and matching history JSON files.
