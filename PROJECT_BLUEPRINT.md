# AMR Sentinel AI — Master Project Blueprint

**Project type:** MSc Bio-AI / Data Science flagship portfolio project  
**Target roles:** Bioinformatics / Bio-AI Engineer, AI/ML Engineer — Drug Discovery, Data Science Engineer — Life Sciences, Computational Biology / Scientific Software Intern  
**Deployment target:** Vercel frontend + Render API, with a zero-hosting-cost target and local training  
**Specification date:** 10 December 2026

---

## 1. Product vision

Build an explainable, modular computational research workbench that connects:

1. Chemical structures and molecular properties.
2. Antibacterial activity and antimicrobial resistance evidence.
3. Molecular potency and drug-target affinity prediction.
4. Mutagenicity and ADMET/toxicity screening.
5. Protein / target context and structure visualisation.
6. Candidate comparison, prioritisation and research reporting.

The product should demonstrate the complete **computational** part of an early discovery workflow: identify compounds → standardise chemistry → calculate descriptors → predict task-specific endpoints → explain model outputs → rank candidates → generate a traceable report. It does not replace synthesis, wet-lab assays, regulatory review, clinical microbiology or medicinal-chemist judgement.

### Positioning statement

> AMR Sentinel AI is an explainable computational antimicrobial and molecular discovery workbench for exploring chemical structures, analysing antimicrobial evidence, predicting selected molecular and biological endpoints, and prioritising research candidates with transparent model limitations.

The name is AMR-focused, but the product also contains a molecular property and safety workbench. Keep the modules distinct in the interface so the application does not imply that every chemical endpoint is an AMR phenotype.

## 2. Product goals

### Primary goals

- Accept a compound by SMILES, common name, PubChem CID, InChI, or uploaded SDF/MOL file.
- Validate and standardise molecular input, preserve the original input and record transformations.
- Display a 2D molecular diagram and a generated 3D conformer where possible.
- Calculate a useful panel of RDKit descriptors and molecular fingerprints.
- Run only prediction models that have a named dataset, task definition, model artefact, evaluation report and applicability-domain policy.
- Display prediction, units, endpoint, confidence/uncertainty, explanation and data provenance.
- Provide AMR phenotype and resistance-gene evidence as separate views.
- Compare multiple compounds and produce a traceable screening report.
- Deploy a lightweight, usable demonstration at no paid hosting cost if free-tier limits permit.

### Secondary goals

- Protein sequence and target-based predictions.
- BindingDB-derived drug-target affinity modelling.
- Molecular docking / structural context as a later optional workflow.
- Compound retrieval and similarity search.
- Candidate generation and multi-objective optimisation only after a validated property-prediction foundation exists.

## 3. Non-goals and safety boundaries

- No antibiotic or treatment recommendations.
- No patient-level diagnosis, treatment selection, dosing, or clinical decision support.
- No claim that predicted MIC/IC50 equals laboratory-measured activity.
- No claim that an in-silico mutagenicity/toxicity prediction proves a compound is safe or unsafe.
- No automatic synthesis instructions, manufacturing protocol, or wet-lab pathogen handling guidance.
- No de-novo molecule generation in the MVP.
- No attempt to train every model simultaneously. Use task-specific models and datasets.

## 4. User personas and principal use cases

### Persona A — Bio-AI / drug-discovery researcher

Wants to paste a SMILES string, inspect its structure and descriptors, run supported screening models, compare it against known compounds and export a transparent report.

### Persona B — AMR / microbiology data analyst

Wants to filter isolates by organism, antibiotic, date, geography and phenotype; inspect MIC/AST measurements and associated resistance-genotype evidence; explore a clearly caveated research model.

### Persona C — Hiring manager / interviewer

Wants evidence that the developer understands chemical data, assay endpoints, scientific validation, ML explainability, API design, reproducible pipelines and deployment.

## 5. Functional modules

### Module 1 — Chemical Compound Lab (MVP, highest priority)

**Inputs:** SMILES; compound name; PubChem CID; InChI; SDF/MOL upload.  
**Processing:** RDKit parse; sanitisation; canonical/isomeric SMILES; standard descriptors; Morgan fingerprint; optional conformer generation.  
**Visuals:** 2D depiction from RDKit; 3D conformer viewer using 3Dmol.js; atom/bond information; descriptor cards.

Minimum descriptor set:
- Molecular formula and molecular weight.
- cLogP / MolLogP (record which descriptor implementation was used).
- TPSA.
- H-bond donors and acceptors.
- Rotatable bond count.
- Ring count and aromatic ring count.
- Formal charge.
- QED (as a heuristic, not a clinical score).
- Morgan fingerprint (radius 2, 2048 bits) for similarity and ML.

3D generation: use RDKit ETKDG conformer generation and MMFF optimisation where supported. A generated conformer is a computational geometry, not an experimental structure. Clearly label it “generated conformer”. If 3D generation fails, show the 2D depiction and a reason; do not fabricate a 3D model.

### Module 2 — Molecular Toxicity / Mutagenicity (MVP)

Initial tasks:
- Ames mutagenicity classification using TDC AMES.
- hERG liability benchmark.
- DILI classification as a small, difficult benchmark; clearly show dataset size and confidence limitations.
- LD50 regression only after checking endpoint definition, units, source and train/test protocol.

Potential later tasks: Tox21 multi-task classification, cytotoxicity endpoint-specific models, carcinogenicity. Do not use a carcinogenicity dataset as a substitute for Ames mutagenicity.

### Module 3 — ADME / ADMET (MVP-lite then expand)

Start with 2–3 distinct benchmark tasks such as aqueous solubility, Caco-2 permeability and CYP inhibition/substrate endpoints. Expand to the TDC ADMET benchmark collection only when the evaluation framework supports each task independently.

Keep endpoints separate. Examples include:
- Absorption: solubility, Caco-2, HIA, P-gp.
- Distribution: BBB penetration, plasma protein binding, volume of distribution.
- Metabolism: CYP inhibition / substrate classification.
- Excretion: half-life and clearance.
- Toxicity: hERG, Ames, DILI, LD50.

Do not combine ADME endpoints into a single generic “ADMET score” unless the scoring method is transparently defined and explicitly labelled as an engineering heuristic.

### Module 4 — Antibacterial activity and MIC (MVP core)

Preferred starting resource: AntiMicrobial-KG and its associated public data/models. It aggregates experimentally measured in-vitro antibacterial MIC evidence and provides a reproducible research starting point.

Potential secondary source: curated ChEMBL activities filtered for organism, assay type, endpoint, units, relation and measurement quality. Use a reproducible extraction workflow and assay-level inclusion rules.

Required output:
- Organism / species group.
- Compound identity and structure.
- MIC value and unit, or predicted MIC with unit.
- Measured vs predicted status.
- Assay provenance / source.
- Model training domain and uncertainty.

**MIC and IC50 must remain separate outcomes.** Do not convert one into the other. MIC is the minimum concentration preventing visible growth under a defined protocol; IC50 is the concentration that gives 50% inhibition in a specified assay.

### Module 5 — Antimicrobial resistance phenotype and genotype (MVP-lite)

Data sources:
- NCBI Pathogen Detection AST Browser for measured AST results.
- NCBI Isolates Browser for isolate metadata and available genome identifiers.
- NCBI AMRFinderPlus / reference catalog for curated AMR gene and mutation evidence.
- BV-BRC as an additional genome / phenotype resource after checking harmonisation and terms.

Keep two outputs separate:
1. **Phenotypic AST evidence:** measured AST, MIC, disk diffusion or submitted S/I/R labels.
2. **Genotypic evidence:** acquired genes and resistance-associated mutations identified by a tool such as AMRFinderPlus.

Do not infer that gene presence always equals phenotypic resistance. Do not train a predictive model on a gene feature that is a direct label proxy without a clear independent evaluation design. Avoid leakage from duplicated isolates, epidemiologically related strains, near-identical genomes, repeated submissions and data derived from the same lab source.

For derived S/I/R labels, retain the breakpoint authority, version, organism, drug, test method, measurement sign and date. EUCAST version 16.1 is listed as current for 24 June–31 December 2026 on the specification date; confirm the current table each time labels are generated. Do not mix EUCAST and CLSI breakpoints.

### Module 6 — Protein / drug-target interaction (Phase 2)

Start with TDC BindingDB_IC50 as a **protein-target binding affinity** benchmark. It is not automatically antibacterial IC50. Input compound SMILES and target amino-acid sequence; predict the target-specific assay endpoint.

Additional endpoints: Kd and Ki remain separate datasets / tasks. Use cold-drug and cold-protein evaluation splits in addition to random splits.

### Module 7 — Protein and complex visualisation (Phase 2)

- Protein sequence viewer and metadata.
- Experimental structure retrieval from RCSB PDB by PDB ID / sequence / target.
- Small-molecule ligand display where coordinates are available.
- Optional generated ligand conformer display.
- 3Dmol.js or Mol* viewer.
- Any docking result must show software/version, receptor preparation, ligand preparation, scoring function and caveat that docking score is not experimental binding affinity.

### Module 8 — Candidate ranking (Phase 2)

A transparent multi-objective ranking view can combine selected model outputs, for example predicted antibacterial MIC, activity probability, Ames risk estimate, hERG risk estimate, solubility and uncertainty. Do not create an opaque global “drug score”.

Use Pareto fronts or clearly documented weighted scoring. Expose the weights, transformations, missing-value treatment and constraints. Exclude candidates outside each model’s applicability domain or mark them as out-of-domain.

### Module 9 — Similarity search and compound retrieval (Phase 2)

Use PubChem lookups and Morgan/Tanimoto similarity over a curated local catalogue. Record compound identifiers and source. Avoid using uncurated vendor catalogs as if they were measured assay datasets.

### Module 10 — Molecular generation / optimisation (Phase 3 research extension)

Possible methods: SELFIES or SMILES Transformer, VAE, graph-based generation, REINVENT-like reinforcement learning, constrained analogue generation. Requirements before release:
- Valid parsing and sanitisation.
- Duplicate and known-compound checks.
- Novelty / similarity reporting.
- Synthesizability heuristic with limitations.
- PAINS / reactive-group alert review with caveats.
- Multi-property prediction with uncertainty and applicability-domain checks.
- Human chemistry review and experimental validation.

Do not market generated molecules as synthesizable, safe, potent or patentable based only on model outputs.

### Module 11 — Biofilm and antibiotic synergy (Phase 3 research extension)

These are valuable but dataset-harmonisation-heavy tasks. Treat as optional until a public, sufficiently sized, well-labelled assay dataset is identified and a careful split/evaluation protocol is agreed. TDC exposes a DrugSyn task family as a starting point for drug synergy research, but confirm its endpoint, data license and suitability for antibiotic combinations before adapting it.

## 6. Recommended MVP feature set

The first public demo should include:
1. Compound lookup / SMILES input.
2. 2D structure and generated 3D conformer.
3. RDKit descriptor / fingerprint panel.
4. TDC AMES model with scaffold validation.
5. One hERG model and one small ADME task (for example solubility) with clear caveats.
6. One antibacterial MIC activity model using AntiMicrobial-KG or a curated ChEMBL subset.
7. A measured AMR/AST data explorer using NCBI data; avoid claiming clinical prediction until independent validation is complete.
8. SHAP explanations for eligible tabular models.
9. Compound comparison and PDF/CSV research report export.

A separate BindingDB protein-target IC50 model is a good second release task, not a substitute for antibacterial potency.

## 7. Technical architecture

### Frontend
- React + Vite + TypeScript.
- Tailwind CSS.
- TanStack Query or equivalent for API state.
- React Router.
- 2D depiction: RDKit-generated SVG returned by API or an RDKit-compatible frontend renderer.
- 3D molecule: 3Dmol.js.
- Protein structure viewer: Mol* or 3Dmol.js.
- Charts: Recharts / Plotly.

### Backend
- FastAPI + Pydantic.
- RDKit chemistry service.
- Task-specific model service (one registered model per endpoint).
- Data provenance and model registry metadata.
- SQLite for local development. For deployment, use stateless inference unless a persistent external database/storage service is configured and its current free-tier terms are verified.

### ML / scientific layer
- Python, pandas, NumPy.
- RDKit.
- scikit-learn, XGBoost.
- PyTorch for deep learning / GNN extensions.
- SHAP; LIME only where useful.
- PyTDC for benchmark access.
- Biopython for sequence parsing.
- AMRFinderPlus as an external tool for sequence-based resistance-gene evidence; do not reimplement its curated reference logic.

### Deployment
- Vercel: static React/Vite build.
- Render: FastAPI service.
- Train models locally or in free notebook sessions; deploy only compact inference artefacts.
- Render free services can sleep and have resource / persistence constraints. Do not rely on a local Render disk for permanent user data or large databases.
- Keep the MVP stateless. Store model artifacts in the deployment image or a versioned artifact location; persist user history only after choosing a suitable database/storage plan.

## 8. Repository structure

```text
amr-sentinel-ai/
  frontend/
    src/app/
    src/components/
    src/features/compound-lab/
    src/features/antimicrobial/
    src/features/admet/
    src/features/amr/
    src/features/reports/
    src/lib/api.ts
  backend/
    app/main.py
    app/api/v1/
    app/core/
    app/schemas/
    app/services/chemistry/
    app/services/predictions/
    app/services/amr/
    app/services/provenance/
    app/models/registry.py
    tests/
  ml/
    configs/
    data_prep/
    features/
    training/
    evaluation/
    explainability/
    artifacts/
    notebooks/
  data/
    raw/             # gitignored
    interim/         # gitignored
    processed/       # gitignored
    reference/       # gitignored unless redistribution permitted
    manifests/
  docs/
  scripts/
  reports/
  .github/
    copilot-instructions.md
  docker/
  README.md
```

Do not commit large datasets, API keys, personal information, or model artefacts unless the repository licence and size are appropriate. Commit dataset manifests, extraction scripts, model cards and small non-sensitive test fixtures.

## 9. Model registry and model cards

Each trained model must have a machine-readable registry entry:

- `model_id`, `task_id`, version, training date.
- Dataset names, source URLs, versions and row counts after curation.
- Label definition, target unit and transformation.
- Input schema and preprocessing version.
- Split strategy and random seed.
- Metrics and confidence intervals where feasible.
- Calibration and uncertainty approach.
- Applicability-domain definition.
- Known biases / limitations.
- Model artefact checksum and source commit.
- Intended use and prohibited uses.

The API must not return a prediction if the model registry lacks a validated model for the requested task.

## 10. Research and portfolio contribution

Potential research question:

> Can a transparent, task-specific computational workflow integrate antibacterial activity, AMR evidence and molecular safety descriptors to prioritise research compounds while preserving assay provenance and uncertainty?

Potential engineering contribution:
- Shared molecular input / feature pipeline with reproducible task-specific datasets.
- A provenance-aware prediction API.
- An explainability / uncertainty interface that distinguishes experimental measurements from model outputs.
- A compound comparison workflow for antimicrobial R&D.

Do not claim novelty until a focused literature review verifies that the proposed combination and methodology add something beyond existing platforms and published work.
