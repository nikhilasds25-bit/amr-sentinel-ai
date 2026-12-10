#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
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
        return ""
    return MurckoScaffold.MurckoScaffoldSmiles(mol=mol)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ic50", default="data/processed/chembl_ic50.csv")
    parser.add_argument("--ames", default="data/raw/tdc/AMES.csv")
    parser.add_argument("--out", default="reports/phase4")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    ic50_path = Path(args.ic50)
    frame = pd.read_csv(ic50_path)
    frame["canonical_smiles"] = frame["smiles"].map(canonical)
    frame["scaffold"] = frame["canonical_smiles"].map(scaffold)
    frame["supported_unit"] = frame["unit"].isin(["nM", "uM", "M", "mM", "pM"])
    frame["exact_relation"] = frame["relation"].eq("=")
    frame["valid_exact"] = frame["exact_relation"] & frame["supported_unit"] & frame["canonical_smiles"].notna() & frame["p_value"].notna()

    target = frame.groupby(["target_id", "target_name", "organism"], dropna=False).agg(
        measurements=("source_record_id", "count"),
        compounds=("compound_id", "nunique"),
        unique_canonical_smiles=("canonical_smiles", "nunique"),
        unique_scaffolds=("scaffold", lambda x: len(set(v for v in x if v))),
        valid_exact_measurements=("valid_exact", "sum"),
        pIC50_mean=("p_value", "mean"),
        pIC50_median=("p_value", "median"),
        pIC50_min=("p_value", "min"),
        pIC50_max=("p_value", "max"),
    ).reset_index()
    target.to_csv(out / "IC50_TARGET_SUMMARY.csv", index=False)

    assay = frame.groupby(["assay_id", "assay_type", "organism", "target_id"], dropna=False).agg(
        measurements=("source_record_id", "count"),
        compounds=("compound_id", "nunique"),
        unique_canonical_smiles=("canonical_smiles", "nunique"),
        standard_type=("endpoint", "first"),
        standard_relation=("relation", lambda x: ",".join(sorted(set(str(v) for v in x)))),
        standard_units=("unit", lambda x: ",".join(sorted(set(str(v) for v in x)))),
        valid_exact_measurements=("valid_exact", "sum"),
        IC50_median_nM=("value_nM", "median"),
        pIC50_mean=("p_value", "mean"),
    ).reset_index()
    assay.to_csv(out / "IC50_ASSAY_SUMMARY.csv", index=False)

    invalid_smiles = int(frame["canonical_smiles"].isna().sum())
    duplicate_rows = int(frame.duplicated(["compound_id", "target_id", "assay_id", "value", "unit", "relation"]).sum())
    duplicate_compound_target_assay = int(frame.duplicated(["compound_id", "target_id", "assay_id"]).sum())
    conflict = frame.groupby(["compound_id", "target_id", "assay_id"])["p_value"].nunique()
    conflicting_measurements = int(conflict.gt(1).sum())
    censored = int((~frame["relation"].eq("=")).sum())
    invalid_units = int((~frame["supported_unit"]).sum())
    extreme = int(((frame["p_value"] < 2) | (frame["p_value"] > 12)).sum())

    quality = pd.DataFrame([
        {"check": "missing_smiles", "count": int(frame["smiles"].isna().sum()), "status": "review"},
        {"check": "invalid_smiles", "count": invalid_smiles, "status": "fail" if invalid_smiles else "pass"},
        {"check": "duplicate_compound_target_assay", "count": duplicate_compound_target_assay, "status": "review"},
        {"check": "duplicate_measurement_rows", "count": duplicate_rows, "status": "review"},
        {"check": "conflicting_measurements", "count": conflicting_measurements, "status": "review"},
        {"check": "censored_measurements", "count": censored, "status": "separate"},
        {"check": "invalid_units", "count": invalid_units, "status": "separate"},
        {"check": "extreme_pIC50_outside_2_to_12", "count": extreme, "status": "review"},
        {"check": "target_count", "count": int(frame["target_id"].nunique()), "status": "review"},
        {"check": "assay_count", "count": int(frame["assay_id"].nunique()), "status": "review"},
    ])
    quality.to_csv(out / "IC50_DATA_QUALITY.csv", index=False)

    ames = pd.read_csv(args.ames)
    ames_smiles = ames["Drug"] if "Drug" in ames else ames["smiles"]
    ames_label = ames["Y"] if "Y" in ames else ames["label"]
    ames_rows = []
    for smiles, label in zip(ames_smiles, ames_label):
        canon = canonical(smiles)
        ames_rows.append((canon, int(label), scaffold(canon) if canon else ""))
    ames_frame = pd.DataFrame(ames_rows, columns=["canonical_smiles", "label", "scaffold"])
    duplicate_ames = int(ames_frame.dropna(subset=["canonical_smiles"]).duplicated("canonical_smiles").sum())
    contradictory = ames_frame.dropna(subset=["canonical_smiles"]).groupby("canonical_smiles")["label"].nunique().gt(1).sum()

    md = f"""# Phase 4 IC50 Dataset Audit

## Dataset identity

- Source: ChEMBL REST API
- Input: `{ic50_path.as_posix()}`
- SHA-256: `{hashlib.sha256(ic50_path.read_bytes()).hexdigest()}`
- Actual input rows: {len(frame)}
- Unique target IDs: {frame['target_id'].nunique()}
- Unique assays: {frame['assay_id'].nunique()}
- Unique compounds: {frame['compound_id'].nunique()}
- Valid exact pIC50 rows: {int(frame['valid_exact'].sum())}

## Scientific assessment

The dataset is a heterogeneous mixture of {frame['target_id'].nunique()} protein targets and {frame['assay_id'].nunique()} assays.
Protein-target IC50 values are not antibacterial IC50 or MIC values. A pooled regression cohort is an exploratory model only unless
target and assay context are explicitly represented. The current model input does not include target representations, so no target-specific
or pooled target-conditioned scientific claim is made.

## Ames audit companion

- TDC Ames rows: {len(ames)}
- Canonical duplicate compounds: {duplicate_ames}
- Canonical compounds with contradictory labels: {int(contradictory)}
- Invalid Ames SMILES: {ames_frame['canonical_smiles'].isna().sum()}

## Data-quality findings

- Missing SMILES: {int(frame['smiles'].isna().sum())}
- Invalid SMILES: {invalid_smiles}
- Duplicate compound-target-assay keys: {duplicate_compound_target_assay}
- Conflicting compound-target-assay measurements: {conflicting_measurements}
- Censored measurements: {censored}
- Unsupported units: {invalid_units}
- Extreme pIC50 values outside [2,12]: {extreme}

Censored measurements, unsupported units and conflicting assay contexts are not silently converted or pooled.
"""
    (out / "IC50_DATA_AUDIT.md").write_text(md, encoding="utf-8")
    print(json.dumps({"ic50_rows": len(frame), "targets": int(frame["target_id"].nunique()), "assays": int(frame["assay_id"].nunique()), "valid_exact": int(frame["valid_exact"].sum())}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
