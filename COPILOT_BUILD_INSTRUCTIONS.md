# Copilot / Coding Agent Build Instructions

You are the senior full-stack Bio-AI engineer implementing **AMR Sentinel AI**. Follow the specifications in `docs/MASTER_BLUEPRINT.md`, `docs/DATA_DICTIONARY.md`, `docs/MODEL_AND_VALIDATION.md`, `docs/API_SPECIFICATION.md`, `docs/UI_SPECIFICATION.md` and `docs/IMPLEMENTATION_ROADMAP.md`.

## Mission

Build a production-minded portfolio application for explainable computational antimicrobial and molecular discovery. Prioritise a working scientific core over a broad mock interface.

## First task: inspect and plan

1. Inspect repository and read all docs listed above.
2. Create a short implementation checklist and map each item to a document requirement.
3. Propose the initial monorepo structure.
4. Implement Phase 1 only: Chemical Lab foundation.
5. Add automated tests before starting Phase 2.

## Required engineering principles

- Use Python + FastAPI for backend; React + Vite + TypeScript for frontend.
- Keep services modular: chemistry, compound retrieval, prediction registry, AMR data, report generation.
- Use RDKit for structure parsing, standardisation, 2D depictions, descriptors, fingerprints and optional conformer generation.
- Use PubChem PUG REST for lookups with timeout, retry/backoff and source attribution.
- Use 3Dmol.js for 3D molecular structure visualisation.
- Use a task registry. Each prediction task must specify required inputs, endpoint, units, model artefact, model version, training dataset, validation metrics and caveats.
- Use Pydantic schemas and typed TypeScript API clients.
- Add tests for invalid SMILES, salt/charge handling, missing PubChem record, API timeout, descriptor output and structure generation failure.
- Include linting, formatting, type checking and tests.
- Add `.gitignore` for raw data, interim data, model checkpoints, secrets, local environments and caches.

## Scientific integrity rules (must follow)

1. MIC and IC50 are separate endpoints. Never mix them.
2. BindingDB IC50 is protein-target binding affinity, not an antibacterial growth IC50.
3. Keep measured values and model predictions visually and structurally separate.
4. Preserve endpoint, unit, assay method, organism, relation (`<`, `>`, etc.), source and record ID.
5. AMR gene identification and AST phenotype are separate evidence types.
6. Do not create S/I/R labels without valid organism/drug/method-specific breakpoint rules and a recorded breakpoint version.
7. Never train/test split multiple rows from the same isolate or near-identical chemical scaffold across partitions if it causes leakage.
8. Do not show mock scores as real. If a model is unavailable, return a proper 503 / unavailable state.
9. No medical or antibiotic prescribing functionality.
10. Do not present predictions as proof of safety, potency, synthesize-ability or clinical efficacy.

## Initial UI pages

- Overview (show actual data/model readiness, not invented counts).
- Chemical Lab.
- Model Registry.
- Data Sources.

Hide later modules behind “Planned” status until their datasets and models are actually ready.

## Phase 1 completion criteria

- User can enter a valid SMILES or search a compound name / PubChem CID.
- Backend returns canonical / isomeric SMILES, InChIKey if available, descriptors and source metadata.
- App displays a 2D molecular structure.
- App displays a generated 3D conformer with a visible “generated conformer” label when successful.
- Invalid SMILES produces clear validation feedback.
- All source requests have timeouts and useful error handling.
- Tests pass and instructions are documented.

## Do not do these things

- Do not build all 18 prediction endpoints with placeholder responses.
- Do not hard-code example metrics or fabricate dataset counts.
- Do not add API keys or secrets to the repository.
- Do not ingest or redistribute a database before checking its licence.
- Do not use a single generic “drug score” without a documented, user-visible formula.
- Do not deploy huge raw datasets or deep learning weights to a free Render instance.

At the end of each phase, update the README, model registry, dataset manifest and roadmap checkboxes. State exactly what is implemented, what is unvalidated and what remains planned.
