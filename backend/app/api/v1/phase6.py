from __future__ import annotations

import json
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors


ROOT = Path(__file__).resolve().parents[4]
router = APIRouter(prefix="/phase6", tags=["phase6"])


class SmilesRequest(BaseModel):
    smiles: str = Field(min_length=1, max_length=4096)
    task: str = "AMES_MUTAGENICITY_CLASSIFICATION"
    target_id: str | None = None
    model: str = "random_forest"


class TargetPredictionRequest(BaseModel):
    smiles: str = Field(min_length=1, max_length=4096)
    assay_id: str | None = None
    model: str = "random_forest"


def fingerprint(smiles):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    return np.asarray(rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048), dtype=np.uint8)


@router.get("/targets")
def targets():
    path = ROOT / "reports/phase6/IC50_TARGET_MODEL_REPORT.csv"
    if not path.exists():
        raise HTTPException(status_code=503, detail={"code": "TARGET_REPORT_UNAVAILABLE", "message": "Target-specific report has not been generated"})
    frame = pd.read_csv(path).where(pd.notna(pd.read_csv(path)), None)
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
        target_value = str(cleaned.get("target_id", ""))
        assay_value = str(cleaned.get("assay_id", ""))
        cleaned["cohort_id"] = f"{target_value}::{assay_value}"
        try:
            calibration_count = int(float(cleaned.get("calibration_count") or 0))
            test_count = int(float(cleaned.get("test_count") or 0))
            validation_count = int(float(cleaned.get("validation_count") or 0))
        except (TypeError, ValueError):
            calibration_count = test_count = validation_count = 0
        cleaned["cohort_validation_status"] = (
            "LIMITED_DATA_COHORT"
            if calibration_count >= 5 and test_count >= 10 and validation_count >= 5
            else "EXPLORATORY_LOW_SAMPLE"
        )
        records.append(cleaned)
    return {"targets": records}


@router.get("/targets/{target_id}")
def target_detail(target_id: str):
    path = ROOT / "reports/phase6/IC50_TARGET_MODEL_REPORT.csv"
    frame = pd.read_csv(path)
    matches = frame.loc[frame["target_id"].astype(str) == target_id]
    if matches.empty:
        return {
            "status": "INSUFFICIENT_DATA",
            "target_id": target_id,
            "prediction": None,
            "reason": "No compatible validated target/assay cohort or target identifier was found.",
        }
    return {"status": "available", "target": matches.iloc[0].where(pd.notna(matches.iloc[0]), None).to_dict()}


@router.post("/ic50/{target_id}")
def target_ic50(target_id: str, payload: TargetPredictionRequest):
    mol = Chem.MolFromSmiles(payload.smiles)
    if mol is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SMILES", "message": "RDKit could not parse the supplied molecular input"})
    split = pd.read_csv(ROOT / "reports/phase6/IC50_TARGET_MODEL_REPORT.csv")
    rows = split.loc[split["target_id"].astype(str) == target_id]
    if payload.assay_id:
        rows = rows.loc[rows["assay_id"].astype(str) == payload.assay_id]
    elif rows["assay_id"].astype(str).nunique() > 1:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "ASSAY_REQUIRED",
                "message": "This target has multiple assay cohorts. Supply assay_id to select the exact target/assay cohort.",
                "available_assay_ids": sorted(rows["assay_id"].astype(str).unique().tolist()),
            },
        )
    if rows.empty:
        return {
            "task_id": "PROTEIN_TARGET_IC50",
            "status": "INSUFFICIENT_DATA",
            "target_id": target_id,
            "prediction": None,
            "reason": "No compatible validated target/assay cohort is registered.",
        }
    row = rows.iloc[0]
    assay_id = str(row["assay_id"])
    lightweight = os.getenv("AMR_DEPLOYMENT_PROFILE", "full").strip().lower() in {"lightweight", "lite", "demo"}
    if lightweight and payload.model != "random_forest":
        return {
            "task_id": "PROTEIN_TARGET_IC50",
            "status": "MODEL_UNAVAILABLE",
            "target_id": target_id,
            "assay_id": assay_id,
            "prediction": None,
            "reason": "The lightweight public deployment exposes target-specific Random Forest inference only. XGBoost is available in the full local research profile.",
        }
    model_name = "random_forest" if payload.model not in {"random_forest", "xgboost"} else payload.model
    artifact_name = f"{target_id}_{assay_id}_{model_name}.joblib"
    artifact = ROOT / "models/phase6/target_specific" / artifact_name
    if not artifact.exists():
        return {
            "task_id": "PROTEIN_TARGET_IC50",
            "status": "MODEL_UNAVAILABLE",
            "target_id": target_id,
            "assay_id": assay_id,
            "prediction": None,
            "reason": "The selected target-specific model artifact is missing.",
        }
    from rdkit.Chem import Descriptors, Lipinski, QED
    fp = list(rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048))
    desc = [
        Descriptors.MolWt(mol), Descriptors.MolLogP(mol), rdMolDescriptors.CalcTPSA(mol),
        Lipinski.NumHDonors(mol), Lipinski.NumHAcceptors(mol), Lipinski.NumRotatableBonds(mol),
        mol.GetRingInfo().NumRings(), rdMolDescriptors.CalcNumAromaticRings(mol),
        Chem.GetFormalCharge(mol), float(QED.qed(mol)),
    ]
    model = joblib.load(artifact)
    value = float(model.predict([np.asarray(fp + desc, dtype=np.float64)])[0])
    try:
        metrics = json.loads(row.get(model_name) or "{}")
    except (TypeError, json.JSONDecodeError):
        metrics = {}
    cohort_counts = {
        "compounds": int(row.get("compounds") or 0),
        "scaffolds": int(row.get("scaffolds") or 0),
        "train": int(row.get("train_count") or 0),
        "validation": int(row.get("validation_count") or 0),
        "calibration": int(row.get("calibration_count") or 0),
        "test": int(row.get("test_count") or 0),
    }
    return {
        "task_id": "PROTEIN_TARGET_IC50",
        "model_id": f"{target_id}-{assay_id}-{model_name}",
        "status": "available",
        "scientific_status": "EXPLORATORY_LOW_SAMPLE",
        "endpoint": "PROTEIN_TARGET_IC50",
        "target_id": target_id,
        "target_name": row["target_name"],
        "assay_id": assay_id,
        "assay_type": row["assay_type"],
        "prediction": {"value": value, "unit": "pIC50"},
        "cohort_counts": cohort_counts,
        "reported_test_metrics": metrics,
        "uncertainty": {"method": "conformal_not_target_specific", "status": "unavailable"},
        "applicability_domain": {"status": "not_evaluated"},
        "explanation": {"status": "unavailable", "reason": "Target-specific GNN attribution not validated."},
        "provenance": "predicted",
        "disclaimer": "Exploratory research prediction from a small target/assay cohort. Independent external validation and target-specific uncertainty intervals are unavailable. Not for clinical, prescribing or experimental go/no-go decisions.",
    }


@router.post("/explain/gnn")
def explain_gnn(payload: SmilesRequest):
    mol = Chem.MolFromSmiles(payload.smiles)
    if mol is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SMILES", "message": "RDKit could not parse the supplied molecular input"})
    path = ROOT / "models/phase6/graph_explanations/ames_gcn_gnnexplainer.json"
    if path.exists():
        report = json.loads(path.read_text(encoding="utf-8"))
        return report
    return {
        "status": "unavailable",
        "method": "GNNExplainer",
        "reason": "GNNExplainer validation artifact is missing.",
    }


@router.post("/calibration/ames")
def calibration_ames(payload: SmilesRequest):
    path = ROOT / "models/phase6/AMES_PHASE6_CALIBRATION.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail={"code": "CALIBRATION_UNAVAILABLE", "message": "Ames calibration report is missing"})
    report = json.loads(path.read_text(encoding="utf-8"))
    raw = 0.5
    mol = Chem.MolFromSmiles(payload.smiles)
    if mol is not None:
        vector = fingerprint(payload.smiles)
        model = joblib.load(ROOT / "models/phase4/phase4_ames_random_forest.joblib")
        raw = float(model.predict_proba([vector])[0, 1])
    selected = report["models"].get(payload.model, report["models"]["random_forest"])
    return {
        "task_id": "AMES_MUTAGENICITY_CLASSIFICATION",
        "model_id": f"ames-phase6-{payload.model}",
        "raw_probability": raw,
        "calibration_status": "validation_only",
        "platt": selected["platt"],
        "isotonic": selected["isotonic"],
        "test_used_for_calibration": False,
        "uncertainty": {"method": "Brier/log-loss/ECE", "status": "calibrated_on_validation_not_test"},
    }


@router.post("/conformal/ic50")
def conformal_ic50(payload: SmilesRequest):
    # The historical pooled model mixes distinct protein targets and assay contexts.
    # It is therefore not exposed as a compound-level or target-specific interval.
    return {
        "status": "unavailable",
        "task_id": "PROTEIN_TARGET_IC50",
        "endpoint": "POOLED_EXPLORATORY_PROTEIN_TARGET_IC50",
        "reason": (
            "The historical pooled conformal artifact combines heterogeneous protein targets and assay contexts, "
            "so it is not suitable for target-specific inference. All currently evaluated target/assay cohorts "
            "have fewer than 9 calibration observations; no finite 90% or 95% target-specific intervals are available."
        ),
        "finite_sample_requirements": {"90_percent_calibration_observations": 9, "95_percent_calibration_observations": 19},
        "target_specific_intervals": "INSUFFICIENT_CALIBRATION",
        "clinical_use": False,
    }


@router.post("/reliability")
def reliability(payload: SmilesRequest):
    mol = Chem.MolFromSmiles(payload.smiles)
    if mol is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SMILES", "message": "RDKit could not parse the supplied molecular input"})
    split = pd.read_csv(ROOT / "data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv")
    query = rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048)
    from rdkit import DataStructs
    similarities = []
    nearest = None
    nearest_smiles = None
    for smiles in split.loc[split["partition"].eq("train"), "canonical_smiles"].head(500):
        mol2 = Chem.MolFromSmiles(smiles)
        if mol2 is None:
            continue
        fp2 = rdMolDescriptors.GetMorganFingerprintAsBitVect(mol2, 2, nBits=2048)
        score = float(DataStructs.TanimotoSimilarity(query, fp2))
        similarities.append(score)
        if nearest is None or score > nearest:
            nearest = score
            nearest_smiles = smiles
    similarities = np.asarray(similarities)
    p5 = float(np.percentile(similarities, 5)) if similarities.size else 0.0
    p25 = float(np.percentile(similarities, 25)) if similarities.size else 0.0
    status = "OUT_OF_DOMAIN" if nearest is None or nearest < p5 else "BORDERLINE" if nearest < p25 else "IN_DOMAIN"
    return {
        "status": status,
        "nearest_training_smiles": nearest_smiles,
        "nearest_training_similarity": nearest,
        "threshold_p5": p5,
        "threshold_basis": "Training-partition 5th and 25th percentile distribution",
        "model_agreement": {"status": "not_evaluated"},
    }


@router.get("/external-validation")
def external_validation():
    return {
        "status": "blocked",
        "ames": "No independent Ames dataset acquired.",
        "protein_target_ic50": "No independent compatible IC50 dataset acquired.",
        "metrics": {},
    }


@router.get("/model-comparison")
def model_comparison():
    path = ROOT / "reports/phase5/MODEL_COMPARISON.csv"
    if not path.exists():
        return {"status": "unavailable", "models": []}
    frame = pd.read_csv(path).where(pd.notna(pd.read_csv(path)), None)
    records = []
    for record in frame.to_dict(orient="records"):
        records.append({k: (float(v) if isinstance(v, (float, np.floating)) and np.isfinite(v) else None if isinstance(v, (float, np.floating)) else str(v) if v is not None else None) for k, v in record.items()})
    return {"status": "available", "models": records}
