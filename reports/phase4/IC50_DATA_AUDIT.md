# Phase 4 IC50 Dataset Audit

## Dataset identity

- Source: ChEMBL REST API
- Input: `data/processed/chembl_ic50.csv`
- SHA-256: `9be1cc8846ed3e17433f2666caa710062d16ad715c3cf75647e04323b71c0295`
- Actual input rows: 5000
- Unique target IDs: 319
- Unique assays: 707
- Unique compounds: 2977
- Valid exact pIC50 rows: 4861

## Scientific assessment

The dataset is a heterogeneous mixture of 319 protein targets and 707 assays.
Protein-target IC50 values are not antibacterial IC50 or MIC values. A pooled regression cohort is an exploratory model only unless
target and assay context are explicitly represented. The current model input does not include target representations, so no target-specific
or pooled target-conditioned scientific claim is made.

## Ames audit companion

- TDC Ames rows: 7278
- Canonical duplicate compounds: 549
- Canonical compounds with contradictory labels: 0
- Invalid Ames SMILES: 0

## Data-quality findings

- Missing SMILES: 0
- Invalid SMILES: 0
- Duplicate compound-target-assay keys: 48
- Conflicting compound-target-assay measurements: 36
- Censored measurements: 0
- Unsupported units: 139
- Extreme pIC50 values outside [2,12]: 23

Censored measurements, unsupported units and conflicting assay contexts are not silently converted or pooled.
