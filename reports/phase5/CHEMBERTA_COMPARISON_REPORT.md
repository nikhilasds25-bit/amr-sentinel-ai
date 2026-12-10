# ChemBERTa Comparison Report

- Checkpoint: `DeepChem/ChemBERTa-77M-MTR`
- Transformers: `5.27.0`
- Tokenizer: `AutoTokenizer` for the same checkpoint
- Pooling: attention-mask mean pooling
- Frozen embeddings: yes
- Fine-tuning: no
- Embedding dimension: 384
- Device: `cpu`
- Ames test rows: 780
- IC50 test rows: 749

Ames ROC-AUC: 0.829502
Ames PR-AUC: 0.846823
IC50 MAE: 1.030509
IC50 RMSE: 1.290914
IC50 R2: 0.342998

License and pretraining data details must be checked from the checkpoint model card before commercial redistribution or release.
