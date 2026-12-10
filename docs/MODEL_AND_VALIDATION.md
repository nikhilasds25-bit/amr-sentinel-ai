# Model development and validation protocol

## 1. Modelling philosophy

Use a strong, interpretable baseline before deep learning. A small, well-curated dataset with leakage-resistant evaluation is more valuable than an impressive neural network trained on duplicated or incompatible assay records.

## 2. Molecular representation ladder

1. RDKit physicochemical descriptors.
2. Morgan / ECFP fingerprints (start with radius 2, 2048 bits; record settings).
3. Fingerprint + descriptors combined.
4. Molecular graph representation and GNN (Phase 2).
5. Pretrained molecular embeddings / Transformer (Phase 3).

For each task compare at least a simple baseline, Random Forest / ExtraTrees and XGBoost. Add MLP/GNN only when dataset size and validation justify it.

## 3. Endpoint-specific modelling plans

| Task | Input | Target | Initial model | Main validation |
|---|---|---|---|---|
| AMES | SMILES | Binary Ames result | RF / XGBoost | Bemis–Murcko scaffold split |
| hERG | SMILES | Benchmark-specific class / inhibition value | RF / XGBoost | Scaffold split + calibration |
| DILI | SMILES | Binary DILI label | RF / XGBoost | Scaffold split; small-sample caution |
| Solubility | SMILES | Endpoint value in dataset unit | RF / XGBoost | Scaffold split; MAE/RMSE |
| Antibacterial MIC | SMILES + organism context | MIC or pMIC | RF / XGBoost | Compound scaffold split; species/assay holdouts |
| Protein-target IC50 | SMILES + protein sequence | Binding affinity / pIC50 | RF baseline / DTI DL | Cold drug + cold protein split |
| AMR phenotype | Genomic features + organism/drug context | AST phenotype | Gradient boosting / sequence model | Group split by strain/cluster, temporal or external validation |

## 4. Important unit and endpoint handling

- MIC: retain original units and inequality signs. If converting to molar units, molecular weight and salt/form must be correct. `pMIC = -log10(MIC in mol/L)` is only valid after unit conversion and appropriate treatment of censored values.
- IC50: `pIC50 = -log10(IC50 in mol/L)` for positive exact molar values. Keep assay ID, assay type, target and organism context.
- Never pool Ki, Kd, IC50, EC50 and MIC into one target column.
- Use log transforms only where scientifically and statistically appropriate; document reverse transforms in the UI.

## 5. Splitting and leakage controls

### Chemical datasets
- Primary: Bemis–Murcko scaffold split.
- Also report random split only for comparison with prior benchmark protocol.
- Check duplicate canonical SMILES, stereoisomer duplicates and salts before splitting.
- Group repeated measurements of the same compound / assay as appropriate.
- For external validity, evaluate compounds from a later time period or an independent source if possible.

### Drug-target interaction
- Report cold-drug split and cold-protein split; random split alone is inadequate for claims about unseen molecules or proteins.
- Keep duplicate compound-target pairs and assay harmonisation explicit.

### AMR datasets
- Split by isolate / strain, not individual AST rows.
- Where possible, group by genomic cluster / lineage and reserve independent sources or later collection dates for external testing.
- Avoid the same isolate appearing in train and test because it was tested against different antibiotics.
- Carefully inspect whether resistance-gene features make the task tautological or leak labels.
- Account for species imbalance, antibiotic imbalance, region, hospital and collection-year bias.

## 6. Metrics

### Classification
- AUROC and AUPRC (always include AUPRC for imbalance).
- Sensitivity, specificity, precision, recall, F1.
- Balanced accuracy and MCC where appropriate.
- Brier score / calibration curve for probability calibration.
- Confusion matrix at documented threshold.

### Regression
- MAE, RMSE, R².
- Median absolute error where useful.
- Observed vs predicted plot and residual plot.
- Report errors in the endpoint's transformed scale and original scale when possible.

### Uncertainty and applicability domain
- Calibrated probabilities for classification.
- Ensemble disagreement or conformal prediction where practical.
- Similarity-to-training-set / scaffold distance for chemical domain flags.
- Explicit `in_domain`, `borderline`, `out_of_domain` status.
- Do not treat model probability as probability of clinical success.

## 7. Explainability

- Tree models: SHAP TreeExplainer / global summary, dependence plot, local waterfall.
- Fingerprints: map important Morgan bits back to atom environments where technically appropriate; show highlighted substructures as an approximate feature attribution, not proof of mechanism.
- GNNs: use a suitable graph explanation method; validate stability and avoid presenting attention weights as explanations without evidence.
- Sequence models: use attribution methods with caution; distinguish correlation from causal mechanism.
- Show explanations only for a model/task with a supported explainer.

## 8. Baseline experiment record

Every experiment must save:
- dataset manifest and checksum;
- preprocessing config;
- model config;
- split indices / split seed;
- software versions;
- metrics JSON;
- prediction CSV for held-out data;
- explanation artefacts;
- model card;
- Git commit hash.

## 9. Release gates

Do not expose a model in the public app until:
1. Its label definition is documented.
2. Dataset terms and intended use are checked.
3. Duplicate / leakage audit passes.
4. The validation split is appropriate.
5. Metrics and baseline comparison are recorded.
6. Model calibration / uncertainty are examined where possible.
7. Applicability-domain handling exists.
8. Model card and endpoint disclaimer are published.
