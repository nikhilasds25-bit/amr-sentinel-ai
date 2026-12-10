import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
REGISTRY_PATH = ROOT / "models" / "model_registry.json"


def registry_path() -> Path:
    return REGISTRY_PATH


def load_registry() -> dict[str, Any]:
    if not REGISTRY_PATH.exists():
        return {"models": []}
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


def get_task(task_id: str) -> dict[str, Any] | None:
    for model in load_registry().get("models", []):
        if model.get("task_id") == task_id:
            return model
    return None
