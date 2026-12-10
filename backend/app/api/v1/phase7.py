from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import numpy as np
from fastapi import APIRouter
from pydantic import BaseModel, Field


ROOT = Path(__file__).resolve().parents[4]
router = APIRouter(prefix="/phase7", tags=["phase7"])


class Phase7Request(BaseModel):
    smiles: str = Field(min_length=1, max_length=4096)


@router.get("/external-validation")
def external_validation():
    report_path = ROOT / "reports/phase7/EXTERNAL_VALIDATION_REPORT.json"
    if not report_path.exists():
        return {"status": "blocked", "metrics": {}, "reason": "No external acquisition report exists."}
    report = json.loads(report_path.read_text(encoding="utf-8"))
    return report


@router.get("/target-conformal")
def target_conformal():
    path = ROOT / "reports/phase7/TARGET_CONFORMAL_REPORT.csv"
    if not path.exists():
        return {"status": "blocked", "cohorts": []}
    frame = pd.read_csv(path)
    records = []
    for record in frame.to_dict(orient="records"):
        cleaned = {}
        for key, value in record.items():
            if isinstance(value, (float, np.floating)):
                cleaned[key] = float(value) if np.isfinite(value) else None
            elif isinstance(value, (int, np.integer)):
                cleaned[key] = int(value)
            elif isinstance(value, (bool, np.bool_)):
                cleaned[key] = bool(value)
            else:
                cleaned[key] = None if value is None else str(value)
        records.append(cleaned)
    return {"status": "available", "cohorts": records}


@router.get("/calibration")
def calibration():
    path = ROOT / "models/phase7/calibration/PHASE7_AMES_CALIBRATION.json"
    if not path.exists():
        return {"status": "blocked", "models": {}}
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/gnn-explainer")
def gnn_explainer():
    path = ROOT / "models/phase6/graph_explanations/ames_gcn_gnnexplainer.json"
    if not path.exists():
        return {"status": "unavailable", "reason": "No GNNExplainer report exists."}
    return json.loads(path.read_text(encoding="utf-8"))


@router.post("/reliability")
def reliability(payload: Phase7Request):
    return {
        "status": "available",
        "target_specific_conformal": "/api/v1/phase7/target-conformal",
        "calibration": "/api/v1/phase7/calibration",
        "gnn_explanation": "/api/v1/phase7/gnn-explainer",
        "warning": "Target-specific conformal intervals are unavailable for cohorts with fewer than five calibration observations.",
    }
