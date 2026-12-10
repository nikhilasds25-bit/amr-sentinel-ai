from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))
from feature_pipeline import ic50_features, morgan_features

from app.services.model_registry import get_task, public_registry, resolve_artifact_path


router = APIRouter(prefix="/predictions", tags=["predictions"])



def morgan_vector(smiles: str):
    vector = morgan_features(smiles)
    if vector is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SMILES", "message": "RDKit could not parse the supplied molecular input"})
    return vector


@router.get("/registry")
def registry():
    return public_registry()


def phase4_gnn(task_id: str, smiles: str, explain: bool):
    model = get_task(task_id)
    if model is None or model.get("status") != "available":
        raise unavailable(task_id, model)
    artifact = resolve_artifact_path(model["artifact_path"])
    if not artifact.exists():
        raise unavailable(task_id, model)
    try:
        import torch
        from torch_geometric.loader import DataLoader
        if str(ROOT / "ml") not in sys.path:
            sys.path.insert(0, str(ROOT / "ml"))
        from phase4_train_gnn import GCN, GAT
        from phase4_graph_pipeline import smiles_to_graph
        checkpoint = torch.load(artifact, map_location="cpu", weights_only=False)
        architecture = GCN if checkpoint["architecture"] == "gcn" else GAT
        predictor = architecture(regression=checkpoint["task"] == "ic50")
        predictor.load_state_dict(checkpoint["state_dict"])
        predictor.eval()
        graph = smiles_to_graph(smiles)
        if graph is None:
            raise HTTPException(status_code=422, detail={"code": "INVALID_SMILES", "message": "RDKit could not parse the supplied molecular input"})
        batch = next(iter(DataLoader([graph], batch_size=1, shuffle=False)))
        with torch.no_grad():
            output = float(predictor(batch).item())
        if checkpoint["task"] == "ames":
            probability = 1.0 / (1.0 + __import__("math").exp(-max(-30, min(30, output))))
            threshold = 0.5
            label = model["positive_label"] if probability >= threshold else model["negative_label"]
            prediction = {"label": label, "probability": probability, "decision_threshold": threshold}
        else:
            value = output * float(checkpoint["scaler_std"] or 1.0) + float(checkpoint["scaler_mean"] or 0.0)
            prediction = {"value": value, "unit": "pIC50"}
        graph_explanation = {
            "method": "Graph-native explanation",
            "status": "not_implemented",
            "baseline_output": None,
            "predicted_output": prediction,
            "contributions": [],
            "validation_status": "not_available",
            "reason": "GNN graph attribution requires a validated GNNExplainer or Integrated Gradients implementation.",
        }
        return {
            "task_id": task_id,
            "model_id": model["model_id"],
            "status": "available",
            "provenance": "predicted",
            "prediction": prediction,
            "uncertainty": {"method": "not_available", "value": None},
            "applicability_domain": "not_evaluated",
            "explanation": graph_explanation,
            "model_card": model,
            "disclaimer": model["disclaimer"],
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "MODEL_LOAD_FAILED", "message": "Registered GNN model could not be loaded or run", "source_error": str(exc)})


class PredictionRequest(BaseModel):
    smiles: str = Field(min_length=1, max_length=4096)
    explain: bool = True


@router.post("/ames-rf")
def ames_rf(payload: PredictionRequest):
    return predict("AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_RF", payload)


@router.post("/ames-xgboost")
def ames_xgboost(payload: PredictionRequest):
    return predict("AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_XGB", payload)


@router.post("/ames-gcn")
def ames_gcn(payload: PredictionRequest):
    return phase4_gnn("AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_GCN", payload.smiles, payload.explain)


@router.post("/ames-gat")
def ames_gat(payload: PredictionRequest):
    return phase4_gnn("AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_GAT", payload.smiles, payload.explain)


@router.post("/ic50-rf")
def ic50_rf(payload: PredictionRequest):
    return predict("PROTEIN_TARGET_IC50_PHASE4_RF", payload)


@router.post("/ic50-xgboost")
def ic50_xgboost(payload: PredictionRequest):
    return predict("PROTEIN_TARGET_IC50_PHASE4_XGB", payload)


@router.post("/ic50-gcn")
def ic50_gcn(payload: PredictionRequest):
    return phase4_gnn("PROTEIN_TARGET_IC50_PHASE4_GCN", payload.smiles, payload.explain)


@router.post("/ic50-gat")
def ic50_gat(payload: PredictionRequest):
    return phase4_gnn("PROTEIN_TARGET_IC50_PHASE4_GAT", payload.smiles, payload.explain)


@router.post("/{task_id}")
def predict(task_id: str, payload: PredictionRequest):
    model = get_task(task_id)
    if model is None or model.get("status") != "available":
        raise unavailable(task_id, model)
    artifact = resolve_artifact_path(model["artifact_path"])
    if not artifact.exists():
        raise unavailable(task_id, model)

    try:
        import joblib
        predictor = joblib.load(artifact)
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "MODEL_LOAD_FAILED", "message": "Registered model could not be loaded", "source_error": str(exc)})

    if model["endpoint"] == "classification":
        vector = morgan_vector(payload.smiles)
    else:
        vector = ic50_features(payload.smiles)
        if vector is None:
            raise HTTPException(status_code=422, detail={"code": "INVALID_SMILES", "message": "RDKit could not parse the supplied molecular input"})
    features = [vector.tolist()]

    if model["endpoint"] == "classification":
        probability = float(predictor.predict_proba(features)[0][1])
        threshold = float(model.get("decision_threshold", 0.5))
        label = model["positive_label"] if probability >= threshold else model["negative_label"]
        return {
            "task_id": task_id,
            "model_id": model["model_id"],
            "status": "available",
            "provenance": "predicted",
            "prediction": {"label": label, "probability": probability, "decision_threshold": threshold},
            "uncertainty": {"method": "model_probability", "value": None},
            "applicability_domain": "not_evaluated",
            "explanation": explanation_for(predictor, features, payload.explain),
            "model_card": model,
            "disclaimer": "Research screening only; not a safety determination or clinical result.",
        }

    value = float(predictor.predict(features)[0])
    return {
        "task_id": task_id,
        "model_id": model["model_id"],
        "status": "available",
        "provenance": "predicted",
        "prediction": {"value": value, "unit": model.get("target_unit", "unknown")},
        "uncertainty": {"method": "not_available", "value": None},
        "applicability_domain": "not_evaluated",
        "explanation": explanation_for(predictor, features, payload.explain),
        "model_card": model,
        "disclaimer": (
            "Pooled exploratory protein-target IC50; measurements span heterogeneous targets/assays and must not be interpreted as target-specific activity. Use the target/assay-specific Phase 6 endpoint. Not an experimental measurement."
            if task_id == "PROTEIN_TARGET_IC50_REGRESSION"
            else "Research prediction only; not an experimental IC50 measurement."
        ),
    }


def explanation_for(predictor, features: list, requested: bool) -> dict:
    if not requested:
        return {"method": "SHAP", "status": "disabled"}
    feature_count = len(features[0]) if features else 0
    if feature_count != 2048:
        return {
            "method": "SHAP",
            "status": "unavailable",
            "reason": "Validated SHAP endpoint is not registered for this feature schema.",
        }
    try:
        import numpy as np
        import shap

        split_path = ROOT / "data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv"
        split = __import__("pandas").read_csv(split_path)
        training = split.loc[split["partition"].isin(["train", "validation"])].head(100)
        background = []
        for smiles in training["canonical_smiles"]:
            mol = __import__("rdkit").Chem.MolFromSmiles(smiles)
            if mol is not None:
                background.append(list(rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048)))
        explainer = shap.TreeExplainer(
            predictor,
            data=np.asarray(background),
            feature_perturbation="interventional",
        )
        values = explainer.shap_values(np.asarray(features), check_additivity=True)
        if isinstance(values, list):
            values = values[1] if len(values) > 1 else values[0]
        elif getattr(values, "ndim", 0) == 3:
            values = values[:, :, 1]
        flat = np.asarray(values).reshape(-1)
        if not np.isfinite(flat).all():
            return {"method": "SHAP", "status": "unavailable", "error": "SHAP returned non-finite contributions"}
        max_abs = float(np.max(np.abs(flat)))
        if max_abs > 100.0:
            return {
                "method": "SHAP",
                "status": "unavailable",
                "error": "SHAP runtime contributions failed numeric sanity bounds",
            }
        order = np.argsort(np.abs(flat))[::-1][:20]
        feature_names = [
            *(f"Morgan_bit_{i}" for i in range(2048)),
            *(
                [] if len(flat) == 2048
                else [
                    "MolWt", "MolLogP", "TPSA", "HBD", "HBA",
                    "RotatableBonds", "RingCount", "AromaticRingCount",
                    "FormalCharge", "QED",
                ]
            ),
        ]
        contributions = [
            {"feature": feature_names[int(index)], "shap_value": float(flat[int(index)])}
            for index in order
            if int(index) < len(feature_names)
        ]
        return {"method": "SHAP TreeExplainer", "status": "attached", "contributions": contributions}
    except Exception as exc:
        return {"method": "SHAP", "status": "unavailable", "error": str(exc)}


def unavailable(task_id: str, model: dict | None = None) -> HTTPException:
    return HTTPException(
        status_code=503,
        detail={
            "code": "MODEL_NOT_AVAILABLE",
            "message": f"No registered, validated model is available for {task_id}",
            "task_id": task_id,
            "registered_status": model.get("status") if model else "unregistered",
        },
    )
