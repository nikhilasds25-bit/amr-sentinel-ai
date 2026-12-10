from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator


ROOT = Path(__file__).resolve().parents[1]
MORGAN_GENERATOR = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)


def morgan(smiles: str):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    return MORGAN_GENERATOR.GetFingerprint(mol)


def canonical(smiles: str):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    return Chem.MolToSmiles(mol, canonical=True, isomericSmiles=True)


@lru_cache(maxsize=2)
def _training_data(task: str):
    """Load committed scaffold-training rows; do not depend on ignored local CSVs."""
    if str(task).upper().startswith("AMES"):
        split_path = ROOT / "data" / "splits" / "phase4" / "AMES_SCAFFOLD_SPLIT_V2.csv"
        dataset = "TDC Ames scaffold training partition"
        frame = pd.read_csv(split_path)
    else:
        split_path = ROOT / "data" / "splits" / "phase4" / "IC50_SCAFFOLD_SPLIT_V2.csv"
        dataset = "ChEMBL protein-target IC50 scaffold training partition"
        frame = pd.read_csv(split_path)

    frame = frame.loc[frame["partition"].astype(str).str.lower().eq("train")]
    rows = []
    fingerprints = []
    seen = set()
    for record in frame.to_dict(orient="records"):
        smiles = str(record.get("canonical_smiles") or "").strip()
        canonical_smiles = canonical(smiles)
        if not canonical_smiles or canonical_smiles in seen:
            continue
        fingerprint = morgan(canonical_smiles)
        if fingerprint is None:
            continue
        seen.add(canonical_smiles)
        rows.append(record)
        fingerprints.append(fingerprint)
    return dataset, tuple(rows), tuple(fingerprints)


def nearest_neighbors(smiles: str, limit: int = 10, task: str = "AMES_MUTAGENICITY_CLASSIFICATION"):
    query_canonical = canonical(smiles)
    query_fp = morgan(smiles)
    if query_fp is None or query_canonical is None:
        return {"status": "invalid", "neighbors": []}

    dataset, rows, fingerprints = _training_data(task)
    if not fingerprints:
        return {"status": "unavailable", "neighbors": [], "reason": "No committed training fingerprints are available."}

    scores = DataStructs.BulkTanimotoSimilarity(query_fp, list(fingerprints))
    ranked = []
    for row, score in zip(rows, scores):
        row_smiles = canonical(str(row.get("canonical_smiles") or ""))
        if not row_smiles or row_smiles == query_canonical:
            continue
        neighbor = {
            "sample_id": str(row.get("sample_id") or ""),
            "canonical_smiles": row_smiles,
            "similarity": float(score),
            "dataset": dataset,
        }
        if str(task).upper().startswith("AMES"):
            label = row.get("label")
            try:
                neighbor["label"] = "mutagenic" if int(label) == 1 else "non-mutagenic"
            except (TypeError, ValueError):
                neighbor["label"] = "not_recorded"
        else:
            neighbor.update({
                "endpoint": "protein-target IC50",
                "target_id": str(row.get("target_id") or ""),
                "target_name": str(row.get("target_name") or ""),
                "assay_id": str(row.get("assay_id") or ""),
                "assay_type": str(row.get("assay_type") or ""),
                "organism": str(row.get("organism") or ""),
                "value": float(row["target_value"]) if pd.notna(row.get("target_value")) else None,
                "unit": "pIC50",
            })
        ranked.append(neighbor)

    ranked.sort(key=lambda item: item["similarity"], reverse=True)
    return {
        "status": "ok",
        "dataset": dataset,
        "training_compounds_compared": len(fingerprints),
        "neighbors": ranked[:limit],
    }


@lru_cache(maxsize=2)
def _domain_reference(task: str):
    """Build a deterministic leave-one-out nearest-neighbour reference distribution."""
    dataset, rows, fingerprints = _training_data(task)
    if len(fingerprints) < 2:
        return dataset, 0.0, 0.0, 0

    # A deterministic subset keeps the one-time reference calculation bounded
    # on the low-memory public service while retaining a broad training sample.
    sample_size = min(300, len(fingerprints))
    stride = max(1, len(fingerprints) // sample_size)
    sample_indices = list(range(0, len(fingerprints), stride))[:sample_size]
    reference_scores = []
    all_fingerprints = list(fingerprints)
    for index in sample_indices:
        scores = DataStructs.BulkTanimotoSimilarity(fingerprints[index], all_fingerprints)
        nearest_other = max((score for other_index, score in enumerate(scores) if other_index != index), default=0.0)
        reference_scores.append(float(nearest_other))
    return (
        dataset,
        float(np.percentile(reference_scores, 5)),
        float(np.percentile(reference_scores, 25)),
        len(reference_scores),
    )


def applicability_domain(smiles: str, task: str = "AMES_MUTAGENICITY_CLASSIFICATION"):
    query = morgan(smiles)
    if query is None:
        return {"status": "invalid", "reason": "RDKit could not parse the supplied SMILES."}

    dataset, rows, fingerprints = _training_data(task)
    if not fingerprints:
        return {"status": "unavailable", "reason": "No valid training fingerprints are available."}

    similarities = np.asarray(
        DataStructs.BulkTanimotoSimilarity(query, list(fingerprints)),
        dtype=float,
    )
    nearest_index = int(np.argmax(similarities))
    nearest = float(similarities[nearest_index])
    reference_dataset, percentile_5, percentile_25, reference_count = _domain_reference(task)
    if nearest < percentile_5:
        status = "out_of_domain"
    elif nearest < percentile_25:
        status = "borderline"
    else:
        status = "in_domain"

    return {
        "status": status,
        "nearest_training_similarity": nearest,
        "nearest_training_smiles": str(rows[nearest_index].get("canonical_smiles") or ""),
        "threshold_5th_percentile": percentile_5,
        "threshold_25th_percentile": percentile_25,
        "training_compounds_compared": len(fingerprints),
        "reference_compounds": reference_count,
        "dataset": dataset,
        "threshold_basis": "Leave-one-out nearest-neighbour Morgan radius-2 Tanimoto reference distribution from a deterministic training subset. Descriptive applicability screen, not a calibrated prediction interval.",
    }
