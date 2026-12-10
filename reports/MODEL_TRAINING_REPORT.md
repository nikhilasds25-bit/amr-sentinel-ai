# Phase 3 Model Training Report

## Ames mutagenicity

- Dataset: Therapeutics Data Commons Ames benchmark
- Source: https://tdcommons.ai/benchmark/admet_group/21ames/
- Raw download: `data/raw/tdc/AMES.csv`
- Download rows: 7,278
- Rows after validity and canonical-SMILES deduplication: 6,729
- Raw checksum SHA-256: `f4a0b36b82c0a7dd03306d6a1b0b455cb28d1784fba87603baba2b7151b0a66e`
- Fingerprints: RDKit Morgan radius 2, 2048 bits
- Split: Bemis-Murcko scaffold, seed 42, 20% test
- Train/test: 5,532 / 1,197

| Model | ROC-AUC | PR-AUC | F1 | Sensitivity | Specificity |
|---|---:|---:|---:|---:|---:|
| Random Forest | 0.8056434947 | 0.8790191322 | 0.8225000000 | 0.8245614035 | 0.6390977444 |
| XGBoost | 0.7593262605 | 0.8584376439 | 0.7614011897 | 0.7218045113 | 0.6516290727 |

Selected registered model: Random Forest.

Random Forest confusion matrix: TN 255, FP 144, FN 140, TP 658.

## Protein-target IC50

- Dataset: Curated exact ChEMBL IC50 measurements
- Source: https://www.ebi.ac.uk/chembl/
- Curated export: `data/processed/chembl_ic50.csv`
- Curated rows before deduplication: 5,000
- Exact usable rows after deduplication and pIC50 validation: 4,708
- Input checksum SHA-256: `9be1cc8846ed3e17433f2666caa710062d16ad715c3cf75647e04323b71c0295`
- Features: 2048-bit Morgan fingerprints plus MolWt, MolLogP, TPSA, HBD, HBA, rotatable bonds, ring count, aromatic ring count, formal charge and QED
- Split: Bemis-Murcko scaffold, seed 42, 20% test
- Train/test: 3,612 / 1,096
- Censored relations and unsupported units were excluded.

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| Random Forest | 0.9639052623 | 1.2112664682 | 0.5079166698 |
| XGBoost | 0.9943060701 | 1.2482519392 | 0.4774067901 |

Selected registered model: Random Forest.

These records are protein-target or target-associated assay IC50 values. They are not antibacterial growth-inhibition IC50 or MIC measurements.

## Generated artifacts

- Ames model: `models/ames_random_forest_scaffold.joblib`
- Ames XGBoost comparison: `models/ames_xgboost_scaffold.joblib`
- Ames validation report: `models/ames_validation_report.json`
- Ames scaffold split: `models/ames_scaffold_split_indices.npz`
- Ames feature schema: `models/ames_feature_schema.json`
- Protein-target IC50 model: `models/protein_target_ic50_random_forest_scaffold.joblib`
- Protein-target IC50 XGBoost comparison: `models/protein_target_ic50_xgboost_scaffold.joblib`
- Protein-target IC50 validation report: `models/protein_target_ic50_validation_report.json`
- Protein-target IC50 feature schema: `models/protein_target_ic50_feature_schema.json`
- Model registry: `models/model_registry.json`

## Limitations

- Ames labels are benchmark assay labels, not a clinical safety determination.
- Scaffold splitting reduces molecular leakage but does not guarantee external generalisation.
- The Ames model is a 50-estimator baseline.
- The ChEMBL export spans heterogeneous protein and assay contexts; pIC50 is not valid for excluded inequalities or unsupported units.
- The IC50 regression model predicts assay-context-dependent pIC50; it must not be interpreted as antibacterial potency.
- SHAP explanations indicate feature contributions for this model and do not establish mechanism or causality.
- Runtime SHAP was integrated but disabled on the live Random Forest artefacts when the installed SHAP/tree combination failed numeric sanity bounds. It returns an explicit unavailable status rather than misleading explanations.
- Dataset terms and source licences must be rechecked before redistribution or commercial deployment.
