from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
REGISTRY_PATH = ROOT / "models" / "model_registry.json"

# The public free-tier demo deliberately exposes only compact, CPU-friendly models.
# The complete model collection remains available for local/research deployments.
LIGHTWEIGHT_MODEL_IDS = {
    "ames-random_forest-scaffold-v1",
}


def deployment_profile() -> str:
    return os.getenv("AMR_DEPLOYMENT_PROFILE", "full").strip().lower()


def is_lightweight_profile() -> bool:
    return deployment_profile() in {"lightweight", "lite", "demo"}


def registry_path() -> Path:
    return REGISTRY_PATH


def resolve_artifact_path(raw_path: str | Path) -> Path:
    """Resolve registry paths portably, including legacy Windows backslashes."""
    normalised = str(raw_path).replace("\\\\", "/").replace("\\", "/")
    candidate = Path(normalised)
    if candidate.is_absolute():
        return candidate
    resolved = (ROOT / candidate).resolve()
    # Prevent accidental traversal outside the project root.
    if ROOT.resolve() not in (resolved, *resolved.parents):
        raise ValueError(f"Artifact path escapes project root: {raw_path}")
    return resolved


def load_registry() -> dict[str, Any]:
    if not REGISTRY_PATH.exists():
        return {"schema_version": "1.0", "models": []}
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


def model_enabled(model: dict[str, Any]) -> bool:
    if not is_lightweight_profile():
        return True
    return model.get("model_id") in LIGHTWEIGHT_MODEL_IDS


def public_registry() -> dict[str, Any]:
    registry = load_registry()
    if is_lightweight_profile():
        registry["models"] = [
            model for model in registry.get("models", []) if model_enabled(model)
        ]
        registry["deployment_profile"] = "lightweight"
        registry["omitted_capabilities"] = [
            "XGBoost inference",
            "GCN/GAT inference",
            "ChemBERTa inference",
            "pooled heterogeneous protein-target IC50",
        ]
    else:
        registry["deployment_profile"] = deployment_profile()
    return registry


def get_task(task_id: str) -> dict[str, Any] | None:
    for model in load_registry().get("models", []):
        if model.get("task_id") == task_id:
            if not model_enabled(model):
                return None
            return model
    return None
