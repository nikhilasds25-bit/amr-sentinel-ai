from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
from rdkit.Chem.Draw import rdMolDraw2D


ROOT = Path(__file__).resolve().parents[4]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

from phase5_similarity_reliability import applicability_domain, nearest_neighbors
from app.services.model_registry import get_task, resolve_artifact_path


router = APIRouter(prefix="/phase5", tags=["phase5"])


class SmilesRequest(BaseModel):
    smiles: str = Field(min_length=1, max_length=4096)
    task: str = "AMES_MUTAGENICITY_CLASSIFICATION"
    limit: int = Field(default=10, ge=1, le=50)


class TargetRequest(BaseModel):
    target_id: str
    smiles: str = Field(min_length=1, max_length=4096)


@router.post("/shap/global")
def shap_global(payload: SmilesRequest):
    try:
        import shap
    except ImportError:
        return shap_unavailable("Optional dependency 'shap' is not installed in this deployment.")
    task = payload.task
    model_suffix = "random_forest"
    if task.startswith("AMES"):
        artifact = ROOT / "models/phase5" if False else ROOT / "models/phase4/phase4_ames_random_forest.joblib"
        split = pd.read_csv(ROOT / "data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv")
        split_sample = split.loc[split["partition"].isin(["train", "validation"])].head(100)
        def fingerprint(smiles):
            mol = Chem.MolFromSmiles(str(smiles))
            return np.asarray(rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048), dtype=np.uint8) if mol else None
        background = np.vstack([fingerprint(s) for s in split_sample["canonical_smiles"]])
        model = joblib.load(artifact)
        explainer = shap.TreeExplainer(model, data=background, feature_perturbation="interventional")
        values = explainer.shap_values(background, check_additivity=True)
        if isinstance(values, list):
            values = values[1] if len(values) > 1 else values[0]
        elif getattr(values, "ndim", 0) == 3:
            values = values[:, :, 1]
        flat = np.asarray(values)
        mean_abs = np.abs(flat).mean(axis=0)
        order = np.argsort(mean_abs)[::-1][:30]
        return {
            "method": "SHAP TreeExplainer",
            "status": "attached",
            "baseline_output": float(np.mean(model.predict_proba(background)[:, 1])) ,
            "feature_or_atom_contributions": [
                {"feature": f"Morgan_bit_{int(i)}", "mean_absolute_shap": float(mean_abs[int(i)])}
                for i in order
            ],
            "numerical_validation": {"finite": bool(np.isfinite(flat).all()), "additivity": True, "shape": list(flat.shape)},
            "reason": None,
        }
    return shap_unavailable("This endpoint requires a registered Phase 5 IC50 global explainer.")


@router.post("/shap/local")
def shap_local(payload: SmilesRequest):
    try:
        import shap
    except ImportError:
        return shap_unavailable("Optional dependency 'shap' is not installed in this deployment.")
    mol = Chem.MolFromSmiles(payload.smiles)
    if mol is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SMILES", "message": "RDKit could not parse the supplied molecular input"})
    if not payload.task.startswith("AMES"):
        return shap_unavailable("Local SHAP is currently exposed for Ames RF; protein-target IC50 regression SHAP was not registered.")
    split = pd.read_csv(ROOT / "data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv")
    tr = split.loc[split["partition"].isin(["train", "validation"])].head(100)
    def fingerprint(smiles):
        m = Chem.MolFromSmiles(str(smiles))
        return np.asarray(rdMolDescriptors.GetMorganFingerprintAsBitVect(m, 2, nBits=2048), dtype=np.uint8) if m else None
    background = np.vstack([fingerprint(s) for s in tr["canonical_smiles"]])
    query = fingerprint(payload.smiles)
    model = joblib.load(ROOT / "models/phase4/phase4_ames_random_forest.joblib")
    explainer = shap.TreeExplainer(model, data=background, feature_perturbation="interventional")
    values = explainer.shap_values(np.vstack([query]), check_additivity=True)
    if isinstance(values, list):
        values = values[1] if len(values) > 1 else values[0]
    elif getattr(values, "ndim", 0) == 3:
        values = values[:, :, 1]
    flat = np.asarray(values).reshape(-1)
    order = np.argsort(np.abs(flat))[::-1][:20]
    bi = {}
    fp = rdMolDescriptors.GetMorganFingerprint(mol, 2, bitInfo=bi)
    highlights = []
    contributions = []
    for index in order:
        index = int(index)
        value = float(flat[index])
        contributions.append({"feature": f"Morgan_bit_{index}", "shap_value": value})
        if index in bi:
            highlights.append({"fingerprint_bit": index, "atom_environment_radius": 2, "substructure_atoms": sorted({atom for radius, atoms in [(r, a) for r, a in bi[index]] for atom in atoms})})
    predicted = float(model.predict_proba(np.vstack([query]))[0, 1])
    baseline = float(np.mean(model.predict_proba(background)[:, 1]))
    return {
        "method": "SHAP TreeExplainer",
        "status": "attached",
        "baseline_output": baseline,
        "predicted_output": predicted,
        "feature_or_atom_contributions": contributions,
        "molecular_highlights": highlights,
        "numerical_validation": {"finite": bool(np.isfinite(flat).all()), "additivity": True, "shape": list(np.asarray(values).shape)},
        "reason": None,
    }


def shap_unavailable(reason):
    return {
        "method": "SHAP",
        "status": "unavailable",
        "numerical_validation": {"finite": None, "additivity": None, "shape": None},
        "reason": reason,
    }


@router.post("/gnn-explanation")
def gnn_explanation(payload: SmilesRequest):
    mol = Chem.MolFromSmiles(payload.smiles)
    if mol is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SMILES", "message": "RDKit could not parse the supplied molecular input"})
    return {
        "method": "GNN graph attribution",
        "status": "unavailable",
        "predicted_output": None,
        "atom_contributions": [],
        "bond_contributions": [],
        "important_subgraphs": [],
        "perturbation_validation": {"status": "not_run", "reason": "No GNN attribution implementation has passed perturbation validation."},
        "reason": "Graph-native explanation is not exposed until GNNExplainer or Integrated Gradients perturbation validation passes.",
    }



@router.post("/ames-atom-sensitivity")
def ames_atom_sensitivity(payload: SmilesRequest):
    """Return per-atom fingerprint-masking sensitivity, not SHAP or a causal explanation."""
    mol = Chem.MolFromSmiles(payload.smiles)
    if mol is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SMILES", "message": "RDKit could not parse the supplied molecular input"})

    model_record = get_task("AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_RF")
    if model_record is None:
        return {"status": "unavailable", "reason": "The lightweight Ames Phase 4 Random Forest artifact is not registered."}
    artifact = resolve_artifact_path(model_record["artifact_path"])
    if not artifact.is_file():
        return {"status": "unavailable", "reason": "The registered Ames Random Forest artifact is missing."}

    try:
        model = joblib.load(artifact)
        bit_info = {}
        fingerprint = rdMolDescriptors.GetMorganFingerprintAsBitVect(
            mol, 2, nBits=2048, bitInfo=bit_info
        )
        vector = np.asarray(fingerprint, dtype=np.uint8)
        baseline_probability = float(model.predict_proba([vector])[0, 1])

        atom_bits = [set() for _ in range(mol.GetNumAtoms())]
        for bit_index, occurrences in bit_info.items():
            for center_atom, radius in occurrences:
                environment_atoms = {int(center_atom)}
                if radius > 0:
                    bond_ids = Chem.FindAtomEnvironmentOfRadiusN(mol, int(radius), int(center_atom))
                    for bond_id in bond_ids:
                        bond = mol.GetBondWithIdx(int(bond_id))
                        environment_atoms.add(bond.GetBeginAtomIdx())
                        environment_atoms.add(bond.GetEndAtomIdx())
                for atom_index in environment_atoms:
                    atom_bits[atom_index].add(int(bit_index))

        contributions = []
        for atom_index, bit_indices in enumerate(atom_bits):
            if not bit_indices:
                continue
            masked = vector.copy()
            masked[list(bit_indices)] = 0
            masked_probability = float(model.predict_proba([masked])[0, 1])
            contributions.append({
                "atom_index": atom_index,
                "atom_symbol": mol.GetAtomWithIdx(atom_index).GetSymbol(),
                "masked_fingerprint_bits": len(bit_indices),
                "masked_probability": masked_probability,
                "delta_probability": baseline_probability - masked_probability,
            })

        contributions.sort(key=lambda item: abs(item["delta_probability"]), reverse=True)
        return {
            "status": "available",
            "method": "Morgan atom-environment bit masking",
            "model_id": model_record["model_id"],
            "baseline_probability": baseline_probability,
            "contributions": contributions[:10],
            "interpretation": "Positive values mean masking this atom's fingerprint environments lowered the model probability; negative values mean it raised the probability.",
            "limitation": "This is a model-sensitivity diagnostic, not SHAP, a causal attribution, or evidence of a biological mechanism. Overlapping fingerprint environments can affect multiple atoms.",
        }
    except Exception as exc:
        return {
            "status": "unavailable",
            "method": "Morgan atom-environment bit masking",
            "reason": "The perturbation calculation could not be completed.",
            "error_type": type(exc).__name__,
        }


@router.post("/similarity")
def similarity(payload: SmilesRequest):
    result = nearest_neighbors(payload.smiles, payload.limit, payload.task)
    if result["status"] == "invalid":
        raise HTTPException(status_code=422, detail={"code": "INVALID_SMILES", "message": "RDKit could not parse the supplied molecular input"})
    return result


@router.post("/applicability-domain")
def applicability(payload: SmilesRequest):
    return applicability_domain(payload.smiles, payload.task)


@router.post("/reliability")
def reliability(payload: SmilesRequest):
    domain = applicability_domain(payload.smiles, payload.task)
    neighbors = nearest_neighbors(payload.smiles, 5)
    return {
        "nearest_training_compound": {
            "canonical_smiles": domain.get("nearest_training_smiles"),
            "tanimoto_similarity": domain.get("nearest_training_similarity"),
        },
        "applicability_domain": domain,
        "model_agreement": {
            "status": "not_available",
            "reason": "Cross-model ensemble disagreement requires prediction outputs on the same submitted compound and compatible endpoint.",
        },
        "uncertainty": {
            "method": "not_implemented",
            "status": "unavailable",
            "reason": "Conformal calibration has not yet been fitted on a calibration partition.",
        },
        "warning": domain["status"] != "in_domain",
    }


@router.get("/target-cohorts")
def target_cohorts():
    path = ROOT / "reports/phase5/TARGET_SPECIFIC_COHORTS.csv"
    if not path.exists():
        raise HTTPException(status_code=503, detail={"code": "REPORT_NOT_AVAILABLE", "message": "Target cohort report has not been generated"})
    frame = pd.read_csv(path)
    records = []
    for record in frame.to_dict(orient="records"):
        cleaned = {}
        for key, value in record.items():
            if isinstance(value, (np.floating, float)):
                cleaned[key] = float(value) if np.isfinite(value) else None
            elif isinstance(value, (np.integer, int)):
                cleaned[key] = int(value)
            elif isinstance(value, (np.bool_, bool)):
                cleaned[key] = bool(value)
            elif value is None:
                cleaned[key] = None
            else:
                cleaned[key] = str(value)
        records.append(cleaned)
    return {"cohorts": records}


@router.post("/target-ic50")
def target_ic50(payload: TargetRequest):
    return {
        "status": "unavailable",
        "code": "TARGET_MODEL_NOT_AVAILABLE",
        "target_id": payload.target_id,
        "endpoint": "PROTEIN_TARGET_IC50",
        "prediction": None,
        "reason": "No target-specific IC50 model has completed a 70/15/15 scaffold validation for this target.",
    }


@router.get("/external-validation")
def external_validation():
    return {
        "status": "blocked",
        "reason": "No independently acquired, method-compatible, non-overlapping Ames or protein-target IC50 external test dataset has passed source and assay compatibility review.",
        "metrics": {},
    }


@router.get("/chemberta")
def chemberta():
    path = ROOT / "models/phase5/CHEMBERTA_PHASE5_REPORT.json"
    if not path.exists():
        return {
            "status": "unavailable",
            "checkpoint": "DeepChem/ChemBERTa-77M-MTR",
            "reason": "The frozen embedding benchmark has not completed.",
        }
    import json
    return json.loads(path.read_text(encoding="utf-8"))
