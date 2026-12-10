# AMR Sentinel AI — Project Pack

**Explainable Antimicrobial Intelligence & Computational Drug Discovery Workbench**

This pack is the implementation specification for a portfolio-grade Bio-AI application. It is written to be usable with GitHub Copilot, Cursor, Claude Code, or another coding agent.

## Start here

1. Read `docs/MASTER_BLUEPRINT.md`.
2. Read `docs/DATASET_CATALOG.csv` and `docs/DATA_ACQUISITION.md` before training anything.
3. Give `COPILOT_BUILD_INSTRUCTIONS.md` to your coding agent as the project-level build brief.
4. Build only the Phase 1 MVP in `docs/IMPLEMENTATION_ROADMAP.md` first.
5. Run the data acquisition scripts in `scripts/` after creating a Python environment.

## What is included

- Product requirements, architecture, module definitions and user workflows.
- Dataset catalog with source URLs, suggested use, acquisition path, known caveats and license checks.
- Data dictionary, model protocol, validation rules, API contract and UI specification.
- Industry-alignment analysis based on public information from relevant Bio-AI / computational discovery organisations.
- Starter scripts for TDC benchmark retrieval, PubChem compound lookup and RDKit validation/descriptor generation.
- Suggested Python dependency files.

## What is not embedded

The pack does **not** redistribute full ChEMBL, BindingDB, NCBI Pathogen Detection, CARD, PDB, ZINC, or TDC databases. Several are large, refreshed regularly, have per-dataset terms, or are supplied through API / browser exports. Instead, this pack records the authoritative source and includes reproducible acquisition scripts where practical. Download the data directly from the source and retain its citation and licence metadata.

## Suggested first-run setup (Windows PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-data.txt
python scripts/download_tdc_benchmarks.py --out data/raw/tdc
python scripts/pubchem_compound_lookup.py --query aspirin --out data/raw/pubchem
```

For RDKit, if the wheel install fails in your environment, use a Conda environment from the official RDKit installation instructions. The project does not require CUDA for its first release.

## Non-negotiable scientific rules

- **Do not combine MIC and IC50.** They represent different endpoints and different assay types.
- **Do not call BindingDB protein-target IC50 an antibacterial IC50.** Keep target-binding affinity as a separate task.
- **Do not claim AMR gene detection is the same as phenotype prediction.** Report gene evidence separately from phenotypic AST labels.
- **Do not derive S/I/R labels without organism-, drug-, method- and version-specific breakpoints.** Preserve EUCAST/CLSI version and measurement inequalities.
- **Do not report unsupported model outputs as actual predictions.** If a model is not trained and validated, the API must return “model unavailable”, not fabricated values.
- Treat every output as research screening only, not clinical or prescribing advice.

## Project status

Phase 1 Chemical Lab foundation is implemented. It provides RDKit validation and descriptors, PubChem lookup, canonical / isomeric SMILES, 2D SVG structure rendering, optional ETKDG/MMFF 3D conformers, 3Dmol.js display, provenance fields and a responsive React interface. It does not include a trained or validated prediction model.

## Phase 1 local startup

Backend:

```powershell
py -3.13 -m pip install -r requirements-api.txt pytest httpx
py -3.13 -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The API health endpoint is `http://127.0.0.1:8000/health`.

Tests:

```powershell
py -3.13 -m pytest -q
cd frontend
npm run build
```

Known limitations: PubChem availability depends on external network access; InChIKey lookup and name/CID resolution require PubChem; 3D rendering requires successful RDKit conformer generation; no model predictions are implemented in this phase.

## Phase 4 status

Phase 4 has completed reproducible dataset and split audits, RF/XGBoost retraining, CPU GCN/GAT training and model registry integration.

- 14 backend tests pass.
- Frontend production build passes.
- Ames: four models have real test metrics.
- Protein-target IC50: four exploratory models have real test metrics.
- Scaffold/compound overlap checks pass.
- CUDA was unavailable; GNNs trained on CPU.
- Live SHAP did not pass numerical/additivity validation and is unavailable, not fabricated.
- GNN graph-native attribution is not yet implemented and is explicitly reported.

See [reports/phase4/PHASE4_COMPLETION_REPORT.md](/D:/Projects/AMR_Sentinel_AI/reports/phase4/PHASE4_COMPLETION_REPORT.md).

## Phase 5 status

Phase 5 added target-cohort auditing, molecular similarity search, applicability-domain assessment,
validated Ames SHAP endpoints, frozen ChemBERTa embeddings and explicit external-validation status.

- 19 backend tests pass.
- Frontend production build passes.
- Frozen ChemBERTa Ames ROC-AUC: 0.829502; PR-AUC: 0.846823.
- Frozen ChemBERTa pooled protein-target IC50 MAE: 1.030509; RMSE: 1.290914; R²: 0.342998.
- 37 target cohorts meet the documented minimum-data rule; 270 are insufficient.
- External validation is blocked by lack of method-compatible, independent, non-overlapping data.
- GNN graph attribution remains explicitly unavailable until perturbation validation passes.

See [reports/phase5/PHASE5_COMPLETION_REPORT.md](/D:/Projects/AMR_Sentinel_AI/reports/phase5/PHASE5_COMPLETION_REPORT.md).

## Phase 2 training and registry

Phase 2 adds the Ames and protein-target IC50 prediction pipelines. The application returns HTTP 503 until a validated model artefact is registered.

```powershell
python scripts/download_tdc_benchmarks.py --datasets AMES --group tox --out data/raw/tdc
python ml/train_ames.py --input data/raw/tdc/AMES.csv

python ml/curate_chembl_ic50.py --target-chemb-id CHEMBL<TARGET_ID> --out data/processed/chembl_ic50.csv
python ml/train_ic50.py --input data/processed/chembl_ic50.csv
```

Training writes immutable split indices, preprocessing metadata, validation reports and model registry JSON under `models/`. Ames reports ROC-AUC, PR-AUC, F1, sensitivity, specificity and confusion matrix. Protein-target IC50 reports MAE, RMSE and R² for exact, positive molar-compatible measurements only.

The IC50 pipeline is explicitly for protein-target IC50 records from ChEMBL. It is not antibacterial growth-inhibition IC50 and does not convert MIC or inequality-censored measurements.

## Phase 6 status

Phase 6 added assay-compatible target-specific IC50 models for 13 cohorts, validation-only Ames calibration, and Phase 6 API/UI surfaces. The historical pooled conformal experiment reported 90% and 95% empirical test coverage of 0.932 and 0.954667, respectively, but it mixes heterogeneous targets/assays and is not exposed as a target-specific interval.

- 13 target/assay cohorts have registered RF/XGB/GCN/GAT artifacts.
- External validation remains blocked.
- GNNExplainer perturbation validation remains unavailable due to installed runtime incompatibility.
- All current target-specific cohorts have insufficient calibration observations for finite 90%/95% intervals.

See reports/phase6/PHASE6_COMPLETION_REPORT.md.



## Phase 7 scientific validation status (review correction)

- The later-offset ChEMBL candidate page overlaps all 500 records with compounds/scaffolds already represented in the existing cohort; it is not independent external validation. External metrics remain unavailable.
- Target-specific conformal calibration reuses the exact Phase 6 training split. Finite split-conformal order statistics require at least 9 calibration observations for a finite 90% interval and at least 19 for a finite 95% interval.
- All 13 currently evaluated target/assay cohorts have fewer than 9 calibration observations; therefore no target-specific 90% or 95% intervals are published. The previously displayed five-observation interval was withdrawn and archived.
- GNNExplainer remains unavailable because of the documented PyTorch Geometric/NumPy negative-stride incompatibility.
- See `reports/phase7/TARGET_CONFORMAL_REPORT.md` and `DEPLOYMENT_AUDIT_REPORT.md`.


The generic pooled IC50 conformal endpoint now returns unavailable because heterogeneous protein targets and assay contexts do not support a target-specific compound interval.
