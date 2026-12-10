# Implementation roadmap

The order is deliberate: prove the science and input pipeline before building the complete dashboard.

## Phase 0 — Repository and research setup

Deliverables:
- Git repository and environment files.
- Project documentation and dataset manifest.
- Dataset folder conventions and `.gitignore`.
- One-page project scope and model card template.

Acceptance:
- New developer can reproduce setup from README.
- No raw datasets or secrets are committed.

## Phase 1 — Chemical Lab foundation

Deliverables:
- SMILES validation and standardisation.
- PubChem single-compound lookup.
- RDKit descriptor calculator.
- 2D SVG depiction.
- 3D conformer generation and SDF output.
- React structure page with 2D / 3D viewer.

Acceptance:
- Valid SMILES yields canonical SMILES, key descriptors and 2D drawing.
- Invalid SMILES returns a useful error.
- 3D failure is explicitly reported; no fake structure appears.
- Preserve user-entered SMILES and the canonicalised value separately.

## Phase 2 — First molecular models

Deliverables:
- TDC AMES baseline with scaffold split.
- TDC hERG baseline.
- One ADME regression benchmark.
- XGBoost / RF baselines, metrics, SHAP summary and model cards.

Acceptance:
- Dataset version and checksum saved.
- No duplicates cross train/test according to the selected group rule.
- AUROC + AUPRC and calibration are reported for classification; MAE/RMSE/R² for regression.
- Prediction API refuses to run if model artefact / registry is missing.
- [x] Ames RF and XGBoost scaffold-split baseline completed with real validation metrics.
- [x] Protein-target IC50 ChEMBL curation, unit conversion and scaffold-split baseline completed.
- [x] Independent Ames and protein-target IC50 prediction APIs use registered validated artefacts.
- [x] Reproducible Ames and IC50 training pipelines implemented.

## Phase 3 — Antibacterial MIC / activity

Deliverables:
- AntiMicrobial-KG data inspected and cited.
- Dataset harmonisation and assay-level inclusion criteria.
- Initial species-group or organism-specific task.
- MIC regression and/or activity classification, kept separate.
- Scaffold and organism / assay holdouts where possible.

Acceptance:
- MIC units, relations and organism identity preserved.
- Original measurement provenance preserved.
- Results compared with baseline / source model if accessible.
- No conversion between MIC and IC50.

## Phase 4 — AMR surveillance

Deliverables:
- NCBI AST CSV/TSV import and parser.
- Isolate metadata join.
- AMRFinderPlus reference/tool setup.
- Genotype evidence and phenotype AST views kept separate.
- Versioned EUCAST breakpoint import for valid derived phenotype labels.

Acceptance:
- Parser preserves MIC sign / inequality.
- Source-submitted phenotype is distinguishable from derived label.
- Duplicate isolate and related-strain split checks pass.
- AMR report includes isolate, source, method and data-quality warnings.

## Phase 5 — Backend + complete frontend MVP

Deliverables:
- FastAPI routes and schemas.
- React dashboard, compound lab, AMES/hERG/ADME cards, MIC workflow and AST explorer.
- Comparison and report export.
- Automated backend / frontend tests.

Acceptance:
- All prediction cards are linked to registered models.
- Model unavailable state works.
- External-source failure / rate limit is handled gracefully.
- Mobile and laptop layouts usable.

## Phase 6 — Industry-grade engineering

Deliverables:
- Dockerfile for API.
- CI checks (lint, tests, type checks).
- Structured logging and request IDs.
- Experiment tracking and model registry.
- Data / model provenance.
- Deployment to Vercel + Render.

Acceptance:
- Clean install and deploy from documented steps.
- No hard-coded secrets.
- Cold-start and free-tier limitations documented.
- API remains stateless unless persistent data service is configured.

## Phase 7 — Phase 2 research extensions

- BindingDB protein-target IC50 / DTI.
- Protein sequence inputs and target visualisation.
- RCSB PDB retrieval.
- Docking as an optional analysis with reproducible software/version details.
- Similarity search over a curated local compound catalogue.

## Phase 8 — Phase 3 research extensions

- TDC DrugSyn / antibiotic synergy data suitability review.
- Biofilm dataset identification and curation.
- Molecular generation with SELFIES / Transformer / VAE / GNN.
- Multi-objective candidate ranking.
- External validation and literature review for publication claims.

## Phase 4 — Dataset audit and graph molecular models

Deliverables:
- IC50 target/assay/data-quality audit.
- Deterministic Ames and IC50 scaffold 70/15/15 splits.
- RF/XGBoost retraining on shared test IDs.
- CPU GCN and GAT training on shared splits.
- Model comparison reports and registry entries.
- SHAP validation status and GNN explanation status.

Acceptance:
- [x] Scaffold and compound overlap checks pass.
- [x] Ames and protein-target IC50 comparison metrics are reported from test partitions.
- [x] GCN and GAT artifacts are saved and load in API tests.
- [x] Unvalidated SHAP and graph attributions return explicit unavailable/not-implemented status.
- [ ] GNN graph-native attribution implementation.
- [ ] GPU/CUDA training.

## Phase 5 — Advanced explainability and scientific validation

Acceptance:
- [x] Target-specific cohort eligibility audit completed.
- [x] Molecular similarity and applicability-domain APIs implemented.
- [x] Frozen ChemBERTa Ames and pooled IC50 baselines trained and evaluated.
- [x] Ames SHAP numerical/additivity experiments pass.
- [x] External validation blocked explicitly; no internal test result mislabeled external.
- [ ] Target-specific RF/XGBoost/GCN/GAT training completed for eligible cohorts.
- [ ] Conformal uncertainty and calibrated probability fitting completed.
- [ ] GNN graph-native attribution perturbation validation completed.

## Phase 6 — Target-specific drug activity and prediction reliability

Acceptance:
- [x] 13 assay-compatible target cohorts trained with RF, XGBoost, GCN and GAT.
- [x] Ames validation-only Platt and isotonic calibration implemented.
- [x] Pooled IC50 scaffold conformal intervals implemented.
- [x] Target, calibration, conformal, reliability and external-status APIs implemented.
- [x] React Research Validation Studio implemented.
- [ ] Independent external Ames/IC50 validation.
- [ ] GNNExplainer successful perturbation validation.
- [ ] Target-specific conformal intervals.

## Portfolio release checklist

- [x] Working Phase 1 Chemical Lab with 2D / 3D structures.
- [ ] Public GitHub repository with clear README and architecture diagram.
- [ ] Deployed app link.
- [ ] At least 3 validated prediction endpoints.
- [ ] One AMR / MIC data workflow.
- [ ] Model cards and validation reports.
- [ ] Data citations and licensing notes.
- [ ] Demo video (2–4 minutes).
- [ ] Short technical report with limitations.
- [ ] CV bullets include only actually implemented, evaluated features.
