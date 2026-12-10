# Workspace-wide Copilot instructions

- Read `COPILOT_BUILD_INSTRUCTIONS.md` and `PROJECT_BLUEPRINT.md` before implementing features.
- Follow the project phases in `docs/IMPLEMENTATION_ROADMAP.md`; implement only the current phase.
- Keep chemical endpoints separate: MIC, antibacterial IC50, protein-target IC50, Ki, Kd and EC50 are not interchangeable.
- Keep measured data and predictions separate in schemas and UI.
- Never invent model metrics, prediction values, dataset counts, external API results or citations.
- Every prediction must reference a registered model, dataset, endpoint/unit, validation report and disclaimer.
- No clinical diagnosis or antibiotic prescribing.
- Preserve data provenance, licences, source IDs, assay context, measurement relation and units.
- Add tests and update docs for every implemented feature.
