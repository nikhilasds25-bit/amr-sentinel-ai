# Phase 4 ML vs GNN Comparison

## Ames mutagenicity

| model         |   roc_auc |   pr_auc |   accuracy |   precision |   recall |       f1 |   sensitivity |   specificity | confusion_matrix                            |
|:--------------|----------:|---------:|-----------:|------------:|---------:|---------:|--------------:|--------------:|:--------------------------------------------|
| RANDOM_FOREST |  0.847004 | 0.855444 |   0.769231 |    0.782609 | 0.782609 | 0.782609 |      0.782609 |      0.754098 | {'tn': 276, 'fp': 90, 'fn': 90, 'tp': 324}  |
| XGBOOST       |  0.81893  | 0.827335 |   0.732051 |    0.759494 | 0.724638 | 0.741656 |      0.724638 |      0.740437 | {'tn': 271, 'fp': 95, 'fn': 114, 'tp': 300} |
| GCN           |  0.807793 | 0.815244 |   0.730769 |    0.720779 | 0.804348 | 0.760274 |      0.804348 |      0.647541 | {'tn': 237, 'fp': 129, 'fn': 81, 'tp': 333} |
| GAT           |  0.835254 | 0.83141  |   0.751282 |    0.730126 | 0.842995 | 0.782511 |      0.842995 |      0.647541 | {'tn': 237, 'fp': 129, 'fn': 65, 'tp': 349} |

All Ames models used the identical Phase 4 test sample IDs from `AMES_SCAFFOLD_SPLIT_V2.csv`.

## Protein-target IC50

| model         |      mae |    rmse |       r2 |   pearson |   spearman |
|:--------------|---------:|--------:|---------:|----------:|-----------:|
| RANDOM_FOREST | 0.925826 | 1.15414 | 0.474847 |  0.690901 |   0.655817 |
| XGBOOST       | 0.969939 | 1.19848 | 0.433715 |  0.662891 |   0.616701 |
| GCN           | 1.11641  | 1.37793 | 0.251445 |  0.517953 |   0.49484  |
| GAT           | 1.12092  | 1.38422 | 0.244593 |  0.511377 |   0.477913 |

All IC50 models used identical test sample IDs from `IC50_SCAFFOLD_SPLIT_V2.csv`. This is an exploratory pooled
protein-target pIC50 comparison across heterogeneous targets and assays. It must not be interpreted as antibacterial
IC50 or MIC performance.

## Hardware

The GNN runtime used cpu; CUDA was False. Training was configured for CPU mini-batches
with 64 samples per batch and early stopping.
