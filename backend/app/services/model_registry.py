from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
REGISTRY_PATH = ROOT / "models" / "model_registry.json"

# The public free-tier app exposes only the compact Phase 4 Ames RF artifact.
# The older Phase 2 registry entry points to a file that is not shipped in Git.
LIGHTWEIGHT_MODEL_IDS = {
    "ames-phase4-random-forest",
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


def _artifact_available(model: dict[str, Any]) -> bool:
    raw_path = model.get("artifact_path")
    if not raw_path:
        return False
    try:
        return resolve_artifact_path(raw_path).is_file()
    except (OSError, ValueError):
        return False


def public_registry() -> dict[str, Any]:
    registry = load_registry()
    visible_models = []
    for model in registry.get("models", []):
        if not model_enabled(model):
            continue
        if not _artifact_available(model):
            continue
        # Copy the row so public responses never mutate the source registry.
        public_model = dict(model)
        public_model.pop("test_sample_ids", None)
        validation = public_model.get("validation_metrics") or public_model.get("validation")
        if isinstance(validation, dict):
            cleaned_validation = dict(validation)
            cleaned_validation.pop("test_sample_ids", None)
            public_model["validation"] = cleaned_validation
        public_model.pop("validation_metrics", None)
        public_model["artifact_available"] = True
        visible_models.append(public_model)
    registry["models"] = visible_models
    registry["deployment_profile"] = deployment_profile()
    if is_lightweight_profile():
        registry["omitted_capabilities"] = [
            "XGBoost inference",
            "GCN/GAT inference",
            "ChemBERTa inference",
            "pooled heterogeneous protein-target IC50",
        ]
    return registry


def get_task(task_id: str) -> dict[str, Any] | None:
    for model in load_registry().get("models", []):
        if model.get("task_id") != task_id:
            continue
        if not model_enabled(model) or not _artifact_available(model):
            return None
        return model
    return None
