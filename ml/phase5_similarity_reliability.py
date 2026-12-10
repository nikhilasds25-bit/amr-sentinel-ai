from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem, DataStructs
from rdkit.Chem import rdMolDescriptors
from rdkit.Chem.Scaffolds import MurckoScaffold


ROOT = Path(__file__).resolve().parents[1]


def morgan(smiles: str):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    return rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048)


def canonical(smiles: str):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    return Chem.MolToSmiles(mol, canonical=True, isomericSmiles=False)


def nearest_neighbors(smiles: str, limit: int = 10):
    query = morgan(smiles)
    if query is None:
        return {"status": "invalid", "neighbors": []}
    frame = pd.read_csv(ROOT / "data/processed/chembl_ic50.csv")
    frame = frame.drop_duplicates(subset=["compound_id", "smiles", "endpoint", "target_id", "assay_id"])
    rows = []
    seen = set()
    query_canon = canonical(smiles)
    for row in frame.itertuples(index=False):
        canon = canonical(row.smiles)
        if canon is None or canon == query_canon or canon in seen:
            continue
        fingerprint = morgan(row.smiles)
        if fingerprint is None:
            continue
        seen.add(canon)
        rows.append({
            "compound_id": row.compound_id,
            "canonical_smiles": canon,
            "similarity": float(DataStructs.TanimotoSimilarity(query, fingerprint)),
            "endpoint": row.endpoint,
            "value": float(row.value),
            "unit": row.unit,
            "relation": row.relation,
            "target_id": row.target_id,
            "target_name": row.target_name,
            "assay_id": row.assay_id,
            "assay_type": row.assay_type,
            "organism": row.organism,
            "source": "ChEMBL",
            "source_record_id": row.source_record_id,
        })
    rows.sort(key=lambda item: item["similarity"], reverse=True)
    return {"status": "ok", "neighbors": rows[:limit]}


def applicability_domain(smiles: str, task: str = "AMES_MUTAGENICITY_CLASSIFICATION"):
    query = morgan(smiles)
    if query is None:
        return {"status": "invalid", "reason": "Invalid SMILES"}
    if task.startswith("AMES"):
        split = pd.read_csv(ROOT / "data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv")
        training = split.loc[split["partition"].eq("train"), "canonical_smiles"].tolist()
    else:
        split = pd.read_csv(ROOT / "data/splits/phase4/IC50_SCAFFOLD_SPLIT_V2.csv")
        training = split.loc[split["partition"].eq("train"), "canonical_smiles"].tolist()
    similarities = []
    nearest = None
    nearest_smiles = None
    for training_smiles in training:
        fp = morgan(training_smiles)
        if fp is None:
            continue
        score = float(DataStructs.TanimotoSimilarity(query, fp))
        similarities.append(score)
        if nearest is None or score > nearest:
            nearest = score
            nearest_smiles = training_smiles
    similarities = np.asarray(similarities)
    if similarities.size == 0:
        return {"status": "unavailable", "reason": "No valid training fingerprints"}
    percentile_5 = float(np.percentile(similarities, 5))
    percentile_25 = float(np.percentile(similarities, 25))
    threshold = percentile_5
    if nearest is None:
        status = "out_of_domain"
    elif nearest < threshold:
        status = "out_of_domain"
    elif nearest < percentile_25:
        status = "borderline"
    else:
        status = "in_domain"
    return {
        "status": status,
        "nearest_training_similarity": nearest,
        "nearest_training_smiles": nearest_smiles,
        "threshold_derived_from_training_p5": threshold,
        "training_median_similarity": float(np.median(similarities)),
        "threshold_basis": "5th percentile of nearest-training-compound Tanimoto distribution",
    }
