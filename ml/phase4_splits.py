#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold


def canonical(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    return Chem.MolToSmiles(mol, canonical=True, isomericSmiles=False)


def scaffold(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    scaf = MurckoScaffold.MurckoScaffoldSmiles(mol=mol)
    return scaf if scaf else "ACYCLIC:" + canonical(smiles)


def group_split(groups, labels, seed=42, train=0.70, val=0.15):
    rng = np.random.default_rng(seed)
    unique = list(groups)
    rng.shuffle(unique)
    counts = {}
    for group in unique:
        mask = groups == group
        vals = labels[mask] if labels is not None else None
        counts[group] = vals

    # Greedy group assignment preserving class balance for classification.
    train_ids, val_ids, test_ids = set(), set(), set()
    train_target = int(len(unique) * train)
    val_target = int(len(unique) * val)
    for group in unique:
        if len(train_ids) + len(val_ids) + len(test_ids) < train_target:
            train_ids.add(group)
        elif len(train_ids) + len(val_ids) + len(test_ids) < train_target + val_target:
            val_ids.add(group)
        else:
            test_ids.add(group)
    return train_ids, val_ids, test_ids


def assign(frame, seed, deduplicate_compounds=False):
    frame = frame.copy()
    frame["canonical_smiles"] = frame["smiles"].map(canonical)
    frame = frame.dropna(subset=["canonical_smiles"]).copy()
    if deduplicate_compounds:
        frame = frame.drop_duplicates("canonical_smiles").copy()
    frame["scaffold"] = frame["canonical_smiles"].map(scaffold)
    if "label" in frame:
        labels = frame["label"].to_numpy()
    else:
        labels = frame["target_value"].to_numpy()
    unique_groups = np.asarray(pd.Series(frame["scaffold"].tolist()).unique(), dtype=object)
    rng = np.random.default_rng(seed)
    rng.shuffle(unique_groups)
    n = len(unique_groups)
    train_n = int(n * 0.70)
    val_n = int(n * 0.15)
    train_groups = set(unique_groups[:train_n])
    val_groups = set(unique_groups[train_n:train_n + val_n])
    test_groups = set(unique_groups[train_n + val_n:])
    frame["partition"] = frame["scaffold"].map(
        lambda value: "train" if value in train_groups else "validation" if value in val_groups else "test"
    )
    return frame


def validate(frame):
    train = set(frame.loc[frame.partition == "train", "scaffold"])
    val = set(frame.loc[frame.partition == "validation", "scaffold"])
    test = set(frame.loc[frame.partition == "test", "scaffold"])
    compounds = frame.groupby("partition")["canonical_smiles"].apply(set)
    report = {
        "train_validation_scaffold_overlap": len(train & val),
        "train_test_scaffold_overlap": len(train & test),
        "validation_test_scaffold_overlap": len(val & test),
        "train_validation_compound_overlap": len(compounds["train"] & compounds["validation"]),
        "train_test_compound_overlap": len(compounds["train"] & compounds["test"]),
        "validation_test_compound_overlap": len(compounds["validation"] & compounds["test"]),
        "missing_sample_ids": int(frame["sample_id"].isna().sum()),
        "partition_counts": frame["partition"].value_counts().to_dict(),
    }
    report["passed"] = all(value == 0 for key, value in report.items() if key.endswith("overlap")) and report["missing_sample_ids"] == 0
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    out = Path("data/splits/phase4")
    out.mkdir(parents=True, exist_ok=True)

    ames = pd.read_csv("data/raw/tdc/AMES.csv")
    ames = ames.rename(columns={"Drug": "smiles", "Y": "label", "Drug_ID": "source_id"})
    ames["source_id"] = ames["source_id"].astype(str)
    ames = ames.loc[ames["smiles"].map(canonical).notna()].copy()
    ames["canonical_smiles"] = ames["smiles"].map(canonical)
    contradictory = ames.groupby("canonical_smiles")["label"].nunique().gt(1)
    contradictory_ids = set(contradictory.index[contradictory])
    ames = ames.loc[~ames["canonical_smiles"].isin(contradictory_ids)].copy()
    ames = assign(ames, args.seed, deduplicate_compounds=True)
    ames["sample_id"] = ames["source_id"].map(lambda value: "AMES:" + value)
    ames["dataset_version"] = "TDC_AMES_2026"
    ames_out = ames[["sample_id", "canonical_smiles", "scaffold", "partition", "label", "dataset_version"]]
    ames_out.to_csv(out / "AMES_SCAFFOLD_SPLIT_V2.csv", index=False)
    ames_validation = validate(ames.assign(sample_id=ames["sample_id"]))

    ic50 = pd.read_csv("data/processed/chembl_ic50.csv")
    ic50 = ic50.loc[ic50["p_value"].notna()].copy()
    ic50 = ic50.rename(columns={"p_value": "target_value", "source_record_id": "source_id"})
    ic50["source_id"] = ic50["source_id"].astype(str)
    ic50 = assign(ic50, args.seed, deduplicate_compounds=False)
    ic50["sample_id"] = ic50["source_id"].map(lambda value: "IC50:" + value)
    ic50["dataset_version"] = "CHEMBL_PROTEIN_TARGET_IC50_EXACT_2026"
    ic50_out = ic50[["sample_id", "canonical_smiles", "scaffold", "partition", "target_value", "dataset_version", "target_id", "target_name", "assay_id", "assay_type", "organism", "relation", "unit", "source_id"]]
    ic50_out.to_csv(out / "IC50_SCAFFOLD_SPLIT_V2.csv", index=False)
    ic50_validation = validate(ic50.assign(sample_id=ic50["sample_id"]))

    report = {
        "seed": args.seed,
        "ames": ames_validation,
        "ic50": ic50_validation,
        "ame_split_sha256": hashlib.sha256((out / "AMES_SCAFFOLD_SPLIT_V2.csv").read_bytes()).hexdigest(),
        "ic50_split_sha256": hashlib.sha256((out / "IC50_SCAFFOLD_SPLIT_V2.csv").read_bytes()).hexdigest(),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    (out / "SPLIT_VALIDATION_REPORT.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if ames_validation["passed"] and ic50_validation["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
