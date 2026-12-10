import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


root = Path(".")
registry_path = root / "models/model_registry.json"
registry = json.loads(registry_path.read_text(encoding="utf-8"))
report = pd.read_csv(root / "reports/phase6/IC50_TARGET_MODEL_REPORT.csv")

entries = []
for row in report.itertuples(index=False):
    target_id = str(row.target_id)
    assay_id = str(row.assay_id)
    prefix = f"{target_id}_{assay_id}"
    for model_type in ("random_forest", "xgboost", "gcn", "gat"):
        suffix = ".joblib" if model_type in ("random_forest", "xgboost") else ".pt"
        artifact = root / "models/phase6/target_specific" / f"{prefix}_{model_type}{suffix}"
        if not artifact.exists():
            continue
        metrics_text = getattr(row, model_type)
        metrics = json.loads(metrics_text) if isinstance(metrics_text, str) and metrics_text != "null" else {}
        entries.append({
            "task_id": f"PROTEIN_TARGET_IC50_PHASE6_{target_id}_{assay_id}",
            "model_id": f"{target_id}-{assay_id}-{model_type}",
            "status": "available",
            "model_type": model_type,
            "endpoint": "regression",
            "target_id": target_id,
            "target_name": row.target_name,
            "organism": row.organism,
            "assay_id": assay_id,
            "assay_type": row.assay_type,
            "target_unit": "pIC50",
            "dataset_version": "CHEMBL_PROTEIN_TARGET_IC50_EXACT_PHASE6",
            "feature_schema_version": "phase4-morgan-v1" if model_type in ("random_forest", "xgboost") else "phase4-pyg-v1",
            "split_manifest_id": f"{prefix}_split",
            "validation_metrics": metrics,
            "artifact_path": str(artifact),
            "artifact_sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
            "training_configuration": {"seed": 42, "phase": "phase6", "epochs": 10 if model_type in ("gcn", "gat") else None},
            "creation_timestamp": datetime.now(timezone.utc).isoformat(),
            "applicability_domain": "not_evaluated",
            "disclaimer": "Assay-compatible target-specific protein-target pIC50 prediction; not antibacterial IC50 or MIC.",
        })

ids = {e["task_id"] for e in entries}
registry["models"] = [m for m in registry["models"] if m.get("task_id") not in ids] + entries
registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
print(json.dumps({"registered_target_models": len(entries)}, indent=2))
