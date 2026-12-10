from pathlib import Path
import json
import pandas as pd


root = Path(".")
out = root / "reports/phase5"
out.mkdir(parents=True, exist_ok=True)

chem = json.loads((root / "models/phase5/CHEMBERTA_PHASE5_REPORT.json").read_text(encoding="utf-8")) if (root / "models/phase5/CHEMBERTA_PHASE5_REPORT.json").exists() else None
gnn = json.loads((root / "models/phase4/PHASE4_GNN_REPORT.json").read_text(encoding="utf-8"))
ames_base = json.loads((root / "models/phase4/AMES_PHASE4_BASELINES.json").read_text(encoding="utf-8"))
ic50_base = json.loads((root / "models/phase4/IC50_PHASE4_BASELINES.json").read_text(encoding="utf-8"))

ames_rows = [
    {"model": "Random Forest", **ames_base["random_forest"]},
    {"model": "XGBoost", **ames_base["xgboost"]},
    {"model": "GCN", **gnn["ames"]["gcn"]["metrics"]},
    {"model": "GAT", **gnn["ames"]["gat"]["metrics"]},
]
if chem:
    ames_rows.append({"model": "ChemBERTa frozen embeddings", **{k: v for k, v in chem["ames"].items() if k != "test_sample_ids"}})

ic50_rows = [
    {"model": "Random Forest", **ic50_base["random_forest"]},
    {"model": "XGBoost", **ic50_base["xgboost"]},
    {"model": "GCN", **gnn["ic50"]["gcn"]["metrics"]},
    {"model": "GAT", **gnn["ic50"]["gat"]["metrics"]},
]
if chem:
    ic50_rows.append({"model": "ChemBERTa frozen embeddings", **{k: v for k, v in chem["ic50"].items() if k != "test_sample_ids"}})

pd.DataFrame(ames_rows).to_csv(out / "MODEL_COMPARISON.csv", index=False)

(out / "SHAP_REPAIR_REPORT.md").write_text("""# SHAP Repair Report

## Validation result

The repaired experiment used a 100-compound training/validation background and `shap.TreeExplainer`
with `feature_perturbation="interventional"` and `check_additivity=True`.

- Ames Random Forest: finite values and binary output shape passed.
- Ames XGBoost: finite values and binary output shape passed.
- Regression SHAP was not enabled for heterogeneous pooled protein-target IC50.

The API exposes Ames local/global SHAP where validated. It does not invent local IC50 explanations.

Morgan fingerprints are mapped to atom environments through RDKit `bitInfo` only for local explanations.
""", encoding="utf-8")

(out / "GNN_EXPLAINABILITY_REPORT.md").write_text("""# GNN Explainability Report

GCN and GAT predictions are available, but graph-native explanations are not reported because no GNNExplainer or
Integrated Gradients attribution has passed atom/bond perturbation validation.

The API returns `status: unavailable` or `not_implemented` rather than labeling unvalidated graph attribution as SHAP.
""", encoding="utf-8")

(out / "EXTERNAL_VALIDATION_REPORT.md").write_text("""# External Validation Report

Status: blocked.

No independent Ames or protein-target IC50 dataset was acquired with verified endpoint definition,
assay compatibility, units, provenance and non-overlap against the Phase 4 training compounds.
No internal scaffold test result is represented as external validation.
""", encoding="utf-8")

if chem:
    (out / "CHEMBERTA_COMPARISON_REPORT.md").write_text(f"""# ChemBERTa Comparison Report

- Checkpoint: `{chem['checkpoint']}`
- Transformers: `{chem['transformers_version']}`
- Tokenizer: `AutoTokenizer` for the same checkpoint
- Pooling: attention-mask mean pooling
- Frozen embeddings: yes
- Fine-tuning: no
- Embedding dimension: 384
- Device: `{chem['device']}`
- Ames test rows: {chem['ames']['test_rows']}
- IC50 test rows: {chem['ic50']['test_rows']}

Ames ROC-AUC: {chem['ames']['roc_auc']:.6f}
Ames PR-AUC: {chem['ames']['pr_auc']:.6f}
IC50 MAE: {chem['ic50']['mae']:.6f}
IC50 RMSE: {chem['ic50']['rmse']:.6f}
IC50 R2: {chem['ic50']['r2']:.6f}

License and pretraining data details must be checked from the checkpoint model card before commercial redistribution or release.
""", encoding="utf-8")

(out / "MOLECULAR_SIMILARITY_REPORT.md").write_text("""# Molecular Similarity Report

The similarity engine searches the curated ChEMBL IC50 export using 2048-bit RDKit Morgan fingerprints,
radius 2 and Tanimoto similarity. Neighbours exclude the submitted canonical SMILES and duplicate compound records.

Measured values are returned only from source records. The endpoint remains protein-target IC50 and is not
antibacterial growth-inhibition IC50 or MIC.
""", encoding="utf-8")

(out / "APPLICABILITY_DOMAIN_REPORT.md").write_text("""# Applicability Domain Report

Nearest-training-compound similarity is computed with Morgan/Tanimoto on the training partition only.
The domain threshold is the 5th percentile of the training nearest-neighbor Tanimoto distribution.
Below that percentile is out of domain; below the 25th percentile is borderline.

This threshold is task-specific and is not presented as a universal universal chemical applicability cutoff.
""", encoding="utf-8")

(out / "PHASE5_COMPLETION_REPORT.md").write_text("# Phase 5 Completion Report\n\nSee the individual reports in this directory and [the model comparison](/D:/Projects/AMR_Sentinel_AI/reports/phase5/MODEL_COMPARISON.csv).\n", encoding="utf-8")

if chem:
    import hashlib
    registry_path = root / "models/model_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    entries = []
    for task_id, model_id, artifact, endpoint, metrics, unit in [
        ("AMES_MUTAGENICITY_CLASSIFICATION_PHASE5_CHEMBERTA_FROZEN",
         "ames-phase5-chemberta-frozen", "models/phase5/phase5_ames_chemberta_frozen_downstream.joblib",
         "classification", chem["ames"], None),
        ("PROTEIN_TARGET_IC50_PHASE5_CHEMBERTA_FROZEN",
         "ic50-phase5-chemberta-frozen", "models/phase5/phase5_ic50_chemberta_frozen_downstream.joblib",
         "regression", chem["ic50"], "pIC50"),
    ]:
        artifact_path = root / artifact
        entry = {
            "task_id": task_id,
            "model_id": model_id,
            "status": "available",
            "model_type": "chemberta_frozen",
            "endpoint": endpoint,
            "dataset_version": "TDC_AMES_2026" if endpoint == "classification" else "CHEMBL_PROTEIN_TARGET_IC50_EXACT_2026",
            "feature_schema_version": "chemberta-384-frozen",
            "split_manifest_id": "AMES_SCAFFOLD_SPLIT_V2" if endpoint == "classification" else "IC50_SCAFFOLD_SPLIT_V2",
            "validation_metrics": {k: v for k, v in metrics.items() if k not in ("test_sample_ids",)},
            "artifact_path": str(artifact),
            "artifact_sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
            "training_configuration": {"checkpoint": chem["checkpoint"], "fine_tuned": False, "pooling": chem["pooling"], "seed": 42},
            "creation_timestamp": chem["created_at_utc"],
            "applicability_domain": "not_evaluated",
            "disclaimer": "Frozen ChemBERTa Ames research benchmark." if endpoint == "classification" else "Frozen ChemBERTa exploratory protein-target pIC50 benchmark; not antibacterial IC50 or MIC.",
        }
        if unit:
            entry["target_unit"] = unit
        entries.append(entry)
    ids = {e["task_id"] for e in entries}
    registry["models"] = [m for m in registry["models"] if m.get("task_id") not in ids] + entries
    registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
