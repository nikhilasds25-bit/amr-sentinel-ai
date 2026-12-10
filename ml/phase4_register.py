import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


root = Path(".")
registry_path = root / "models" / "model_registry.json"
existing = json.loads(registry_path.read_text(encoding="utf-8"))
phase4 = json.loads((root / "models" / "phase4" / "PHASE4_GNN_REPORT.json").read_text(encoding="utf-8"))
ames = json.loads((root / "models" / "phase4" / "AMES_PHASE4_BASELINES.json").read_text(encoding="utf-8"))
ic50 = json.loads((root / "models" / "phase4" / "IC50_PHASE4_BASELINES.json").read_text(encoding="utf-8"))
split_manifest = json.loads((root / "data" / "splits" / "phase4" / "SPLIT_VALIDATION_REPORT.json").read_text(encoding="utf-8"))


def artifact(path):
    path = root / path
    return str(path), hashlib.sha256(path.read_bytes()).hexdigest()


entries = []
def add(task_id, model_id, model_type, endpoint, file, metrics, feature_schema, disclaimer, target_unit=None):
    path, sha = artifact(file)
    entry = {
        "task_id": task_id,
        "model_id": model_id,
        "status": "available",
        "model_type": model_type,
        "endpoint": "classification" if endpoint == "classification" else "regression",
        "dataset_version": "TDC_AMES_2026" if task_id.startswith("AMES") else "CHEMBL_PROTEIN_TARGET_IC50_EXACT_2026",
        "dataset_hash": split_manifest["ame_split_sha256"] if task_id.startswith("AMES") else split_manifest["ic50_split_sha256"],
        "feature_schema_version": "phase4-morgan-v1" if model_type in ("random_forest", "xgboost") else "phase4-pyg-v1",
        "split_manifest_id": "AMES_SCAFFOLD_SPLIT_V2" if task_id.startswith("AMES") else "IC50_SCAFFOLD_SPLIT_V2",
        "validation_metrics": metrics,
        "artifact_path": path,
        "artifact_sha256": sha,
        "training_configuration": {"seed": 42, "phase": "phase4"},
        "creation_timestamp": datetime.now(timezone.utc).isoformat(),
        "applicability_domain": "not_evaluated",
        "disclaimer": disclaimer,
    }
    if target_unit:
        entry["target_unit"] = target_unit
    entry["validation"] = metrics
    if endpoint == "classification":
        entry["positive_label"] = "mutagenicity predicted"
        entry["negative_label"] = "mutagenicity not predicted"
    entries.append(entry)


add("AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_RF", "ames-phase4-random-forest", "random_forest", "classification",
    "models/phase4/phase4_ames_random_forest.joblib", ames["random_forest"], "phase4-morgan-v1",
    "Research Ames mutagenicity benchmark prediction; not a clinical safety determination.")
add("AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_XGB", "ames-phase4-xgboost", "xgboost", "classification",
    "models/phase4/phase4_ames_xgboost.joblib", ames["xgboost"], "phase4-morgan-v1",
    "Research Ames mutagenicity benchmark prediction; not a clinical safety determination.")
add("AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_GCN", "ames-phase4-gcn", "gcn", "classification",
    "models/phase4/phase4_ames_gcn.pt", phase4["ames"]["gcn"]["metrics"], "phase4-pyg-v1",
    "Research Ames mutagenicity benchmark prediction; not a clinical safety determination.")
add("AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_GAT", "ames-phase4-gat", "gat", "classification",
    "models/phase4/phase4_ames_gat.pt", phase4["ames"]["gat"]["metrics"], "phase4-pyg-v1",
    "Research Ames mutagenicity benchmark prediction; not a clinical safety determination.")

add("PROTEIN_TARGET_IC50_PHASE4_RF", "ic50-phase4-random-forest", "random_forest", "regression",
    "models/phase4/phase4_ic50_random_forest.joblib", ic50["random_forest"], "phase4-morgan-v1",
    "Exploratory protein-target pIC50 prediction; not antibacterial IC50 or MIC.", "pIC50")
add("PROTEIN_TARGET_IC50_PHASE4_XGB", "ic50-phase4-xgboost", "xgboost", "regression",
    "models/phase4/phase4_ic50_xgboost.joblib", ic50["xgboost"], "phase4-morgan-v1",
    "Exploratory protein-target pIC50 prediction; not antibacterial IC50 or MIC.", "pIC50")
add("PROTEIN_TARGET_IC50_PHASE4_GCN", "ic50-phase4-gcn", "gcn", "regression",
    "models/phase4/phase4_ic50_gcn.pt", phase4["ic50"]["gcn"]["metrics"], "phase4-pyg-v1",
    "Exploratory protein-target pIC50 prediction; not antibacterial IC50 or MIC.", "pIC50")
add("PROTEIN_TARGET_IC50_PHASE4_GAT", "ic50-phase4-gat", "gat", "regression",
    "models/phase4/phase4_ic50_gat.pt", phase4["ic50"]["gat"]["metrics"], "phase4-pyg-v1",
    "Exploratory protein-target pIC50 prediction; not antibacterial IC50 or MIC.", "pIC50")

phase4_ids = {e["task_id"] for e in entries}
existing["models"] = [m for m in existing.get("models", []) if m.get("task_id") not in phase4_ids] + entries
registry_path.write_text(json.dumps(existing, indent=2), encoding="utf-8")
print(json.dumps(existing, indent=2))
