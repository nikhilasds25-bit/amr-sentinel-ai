# UI / UX specification

## Visual direction

Scientific SaaS interface: clean, modern, high-contrast, calm and professional. Use a light neutral canvas with dark navy navigation and restrained teal/blue accents. Prioritise legibility and scientific provenance over futuristic decoration.

## App shell

- Left navigation rail.
- Top bar with global compound search, model/data status and user menu.
- Main working area with responsive cards and data tables.
- Persistent visible note: research tool, not clinical decision support.

## Navigation

1. Overview
2. Chemical Lab
3. Antibacterial Activity
4. AMR Surveillance
5. Safety & ADMET
6. Drug–Target Lab (Phase 2)
7. Candidate Comparison
8. Research Reports
9. Dataset / Model Registry

Hide future modules or label them “planned”; do not build fake interactive buttons for unavailable functionality.

## Chemical Lab layout

Left panel:
- Compound name / CID / SMILES search.
- Input validation and warnings.
- Uploaded structure file action.

Centre panel:
- 2D molecule depiction.
- 3D viewer tab / conformer status.
- Toggle labels, ball-and-stick / stick / surface style where supported.

Right panel:
- Descriptor cards: molecular weight, LogP, TPSA, HBD, HBA, rotatable bonds, formal charge, QED.
- Canonical / isomeric SMILES and InChIKey with copy actions.
- Similarity search action.

Bottom tabs:
- Prediction results.
- SHAP / substructure attribution.
- Data provenance.
- Model card.

## Prediction result card

Every output must show:
- Endpoint name and precise target definition.
- Predicted vs measured badge / label.
- Value and unit.
- Model name/version.
- Training dataset and validation metric.
- Confidence / uncertainty and domain flag.
- Explanation panel when supported.
- Date and source provenance.

Never use a generic green “safe” badge for mutagenicity or toxicity. Display “predicted low/high liability” or the task label with explicit uncertainty; do not call a compound safe.

## AMR surveillance view

- Filters: organism, antibiotic, country, date, source, phenotype, MIC unit.
- Table: isolate, antibiotic, measurement, relation, source, method, date.
- Separate gene-evidence panel showing AMRFinderPlus result/version.
- If derived S/I/R, show breakpoint authority/version and exact rule.
- Warnings for missing method, unknown breakpoints, nonstandard metadata and duplicates.

## Accessibility and responsiveness

- Keyboard navigable controls.
- Text labels for all graphs and colours.
- Responsive layout for laptop and mobile.
- Export data tables to CSV with source columns.
- Use accessible contrast and avoid relying on colour alone for resistant/susceptible labels.
