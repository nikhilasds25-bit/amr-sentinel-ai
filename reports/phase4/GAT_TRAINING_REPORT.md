# GAT Training Report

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

- ROC-AUC: 0.8352538211768432
- PR-AUC: 0.8314095887652546
- Accuracy: 0.7512820512820513
- Precision: 0.7301255230125523
- Recall: 0.8429951690821256
- F1: 0.7825112107623319
- Sensitivity: 0.8429951690821256
- Specificity: 0.6475409836065574

Confusion matrix: TN 237, FP 129, FN 65, TP 349.

## Exploratory protein-target pIC50 test performance

- MAE: 1.1209150179694682
- RMSE: 1.3842178318861387
- R²: 0.24459314018138145
- Pearson: 0.5113773746527335
- Spearman: 0.47791315448466837

These pIC50 metrics describe a heterogeneous exploratory protein-target cohort and are not antibacterial IC50 or MIC performance.

Artifacts: `models/phase4/phase4_ames_gat.pt`, `models/phase4/phase4_ic50_gat.pt`, and matching history JSON files.
