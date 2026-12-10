from pathlib import Path
import csv
import json


root = Path(".")
out = root / "reports/phase6"
out.mkdir(parents=True, exist_ok=True)

(out / "EXTERNAL_AMR_VALIDATION.md").write_text("""# External Ames Mutagenicity Validation

Status: blocked.

No independently acquired Ames experimental dataset passed source, assay-method, unit, compound identifier,
license and training-compound overlap review. Therefore no external ROC-AUC, PR-AUC, F1, sensitivity or specificity
is reported. The original Phase 4 scaffold test split is explicitly not external validation.

Exact blocker:

- No independent experimental Ames source was acquired and checked in this run.
- A same-dataset scaffold split cannot substitute for a source-external cohort.
""", encoding="utf-8")

(out / "EXTERNAL_IC50_VALIDATION.md").write_text("""# External Protein-Target IC50 Validation

Status: blocked.

No independent, target-compatible, assay-compatible, unit-compatible IC50 dataset passed provenance, overlap
and redistribution review. No external MAE, RMSE, R2, Pearson or Spearman metrics are reported.

The curated ChEMBL cohort is used for internal scaffold validation only.
""", encoding="utf-8")

with (out / "EXTERNAL_DATA_OVERLAP.csv").open("w", newline="", encoding="utf-8") as handle:
    writer = csv.DictWriter(handle, fieldnames=["source", "classification", "status", "canonical_overlap", "scaffold_overlap", "identifier_overlap", "reason"])
    writer.writeheader()
    writer.writerows([
        {"source": "PubChem BioAssay Ames", "classification": "not_acquired", "status": "blocked", "canonical_overlap": "unknown", "scaffold_overlap": "unknown", "identifier_overlap": "unknown", "reason": "Independent endpoint/method and terms were not verified in this run."},
        {"source": "Independent ChEMBL snapshot", "classification": "not_acquired", "status": "blocked", "canonical_overlap": "unknown", "scaffold_overlap": "unknown", "identifier_overlap": "unknown", "reason": "No later or independent snapshot was acquired and deduplicated."},
        {"source": "BindingDB IC50", "classification": "not_acquired", "status": "blocked", "canonical_overlap": "unknown", "scaffold_overlap": "unknown", "identifier_overlap": "unknown", "reason": "Protein-target source requires target/assay compatibility review and is not antibacterial IC50."},
    ])
