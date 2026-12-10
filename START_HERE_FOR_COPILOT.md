# Start here — Copilot build prompt

Copy the prompt below into GitHub Copilot Chat / Agent mode after opening this folder as the workspace. Make the agent read the project files before generating code.

---

You are the lead engineer for **AMR Sentinel AI**, a Bio-AI portfolio application. First read `README.md`, `PROJECT_BLUEPRINT.md`, every file under `docs/`, and `COPILOT_BUILD_INSTRUCTIONS.md`. Do not start coding until you have summarised the requirements and proposed a phased task list.

Build Phase 1 only: a robust Chemical Lab using React + Vite + TypeScript, FastAPI, RDKit and PubChem PUG REST. It must accept SMILES / compound name / PubChem CID, validate chemical input, calculate RDKit descriptors, return canonical and isomeric SMILES, render a 2D structure, generate an optional 3D conformer, and show that conformer in 3Dmol.js. Include error handling, tests, provenance, input limits and accessible responsive design.

Follow the scientific integrity rules in `COPILOT_BUILD_INSTRUCTIONS.md`. Do not create fake model scores, placeholder “safe” labels, synthetic metrics or unimplemented prediction buttons. Do not combine MIC and IC50. Do not call BindingDB protein-target IC50 an antibacterial IC50. Hide unimplemented modules or label them Planned.

Before finishing, run tests, list files created, document local startup commands, state any limitations, and update the roadmap with only verified completed items. Wait for human review before moving to Phase 2.

---

## Suggested next prompts after Phase 1

1. “Implement the TDC AMES data retrieval and reproducible dataset audit. Do not train a model yet; inspect labels, missingness, duplicates, SMILES validity and licence notes, then produce a data-quality report.”
2. “Train a scaffold-split AMES baseline using RDKit Morgan fingerprints, Random Forest and XGBoost. Save split indices, metrics, calibration, SHAP explanation artefacts and a model card. Compare against a dummy baseline.”
3. “Add the TDC hERG benchmark as a separate task with the exact TDC endpoint definition and its own model card.”
4. “Add the AntiMicrobial-KG MIC dataset after verifying current download format, source attribution and licence. Build an organism-aware MIC task, keep MIC separate from IC50, and validate on held-out scaffolds.”
5. “Add NCBI AST CSV/TSV import. Preserve MIC inequality signs and source-submitted labels. Do not derive S/I/R without versioned organism/drug/method-specific breakpoints.”
