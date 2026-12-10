#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
from rdkit.Chem.Scaffolds import MurckoScaffold


def canonical(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    return Chem.MolToSmiles(mol, canonical=True, isomericSmiles=False) if mol else None


def main():
    out = Path("models/phase7/conformal")
    report_dir = Path("reports/phase7")
    out.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    source = pd.read_csv("data/processed/chembl_ic50.csv")
    source = source.loc[
        source["relation"].eq("=")
        & source["unit"].isin(["nM", "uM", "M", "mM", "pM"])
        & source["p_value"].notna()
    ].copy()
    source["canonical_smiles"] = source["smiles"].map(canonical)
    source = source.dropna(subset=["canonical_smiles"])
    source["scaffold"] = source["canonical_smiles"].map(
        lambda s: MurckoScaffold.MurckoScaffoldSmiles(mol=Chem.MolFromSmiles(s)) or "ACYCLIC:" + s
    )
    target_report = pd.read_csv("reports/phase6/IC50_TARGET_MODEL_REPORT.csv")

    rows = []
    for row in target_report.itertuples(index=False):
        cohort = source.loc[
            source["target_id"].astype(str).eq(str(row.target_id))
            & source["organism"].astype(str).eq(str(row.organism))
            & source["assay_id"].astype(str).eq(str(row.assay_id))
            & source["assay_type"].astype(str).eq(str(row.assay_type))
        ].copy()
        unique_scaffolds = cohort["scaffold"].nunique()
        if len(cohort) < 30 or unique_scaffolds < 10:
            rows.append({
                "target_id": row.target_id,
                "assay_id": row.assay_id,
                "status": "INSUFFICIENT_DATA",
                "calibration_count": 0,
                "test_count": 0,
                "reason": "Fewer than 30 compounds or 10 scaffolds after assay-compatible filtering.",
            })
            continue

        cohort = cohort.drop_duplicates(subset=["canonical_smiles", "assay_id"])
        groups = np.asarray(pd.Series(cohort["scaffold"].tolist()).drop_duplicates().tolist(), dtype=object)
        rng = np.random.default_rng(42)
        rng.shuffle(groups)
        n = len(groups)
        train_n = int(n * 0.65)
        val_n = int(n * 0.10)
        cal_n = int(n * 0.10)
        if train_n < 1 or val_n < 1 or cal_n < 1 or train_n + val_n + cal_n >= n:
            rows.append({
                "target_id": row.target_id,
                "assay_id": row.assay_id,
                "status": "INSUFFICIENT_DATA",
                "calibration_count": 0,
                "test_count": 0,
                "reason": "Insufficient scaffold groups for isolated train/validation/calibration/test partitions.",
            })
            continue
        train_groups = set(groups[:train_n])
        val_groups = set(groups[train_n:train_n + val_n])
        cal_groups = set(groups[train_n + val_n:train_n + val_n + cal_n])
        test_groups = set(groups[train_n + val_n + cal_n:])
        cohort["partition"] = cohort["scaffold"].map(
            lambda s: "train" if s in train_groups else "validation" if s in val_groups else "calibration" if s in cal_groups else "test"
        )
        calibration_count = int(cohort["partition"].eq("calibration").sum())
        test_count = int(cohort["partition"].eq("test").sum())
        if calibration_count < 5:
            rows.append({
                "target_id": row.target_id,
                "assay_id": row.assay_id,
                "status": "INSUFFICIENT_CALIBRATION",
                "calibration_count": calibration_count,
                "test_count": test_count,
                "reason": "Fewer than 5 calibration observations; conformal quantile would be unstable.",
            })
            continue

        def features(smiles):
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                return None
            from rdkit.Chem import Descriptors, Lipinski, QED
            fp = list(rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048))
            desc = [
                Descriptors.MolWt(mol), Descriptors.MolLogP(mol), rdMolDescriptors.CalcTPSA(mol),
                Lipinski.NumHDonors(mol), Lipinski.NumHAcceptors(mol), Lipinski.NumRotatableBonds(mol),
                mol.GetRingInfo().NumRings(), rdMolDescriptors.CalcNumAromaticRings(mol),
                Chem.GetFormalCharge(mol), float(QED.qed(mol)),
            ]
            return np.asarray(fp + desc, dtype=np.float64)

        X = np.vstack(cohort["canonical_smiles"].map(features).tolist())
        y = cohort["p_value"].to_numpy(dtype=float)
        train_mask = cohort["partition"].eq("train").to_numpy() | cohort["partition"].eq("validation").to_numpy()
        cal_mask = cohort["partition"].eq("calibration").to_numpy()
        test_mask = cohort["partition"].eq("test").to_numpy()
        artifact = Path("models/phase6/target_specific") / f"{row.target_id}_{row.assay_id}_random_forest.joblib"
        if not artifact.exists():
            rows.append({"target_id": row.target_id, "assay_id": row.assay_id, "status": "MODEL_UNAVAILABLE", "reason": "No target-specific RF artifact exists.", "calibration_count": calibration_count, "test_count": test_count})
            continue
        model = joblib.load(artifact)
        calibration_prediction = model.predict(X[cal_mask])
        residual = np.abs(y[cal_mask] - calibration_prediction)
        test_prediction = model.predict(X[test_mask])
        test_actual = y[test_mask]
        interval_rows = {}
        for coverage in (0.90, 0.95):
            quantile = float(np.quantile(residual, coverage))
            lower = test_prediction - quantile
            upper = test_prediction + quantile
            interval_rows[str(coverage)] = {
                "quantile": quantile,
                "empirical_coverage": float(np.mean((test_actual >= lower) & (test_actual <= upper))),
                "mean_width": float(np.mean(upper - lower)),
                "median_width": float(np.median(upper - lower)),
                "test_count": int(test_mask.sum()),
            }
        split_path = out / f"{row.target_id}_{row.assay_id}_split.csv"
        cohort.to_csv(split_path, index=False)
        rows.append({
            "target_id": row.target_id,
            "assay_id": row.assay_id,
            "status": "available",
            "calibration_count": calibration_count,
            "test_count": test_count,
            "train_count": int(cohort["partition"].eq("train").sum()),
            "validation_count": int(cohort["partition"].eq("validation").sum()),
            "coverage_90": interval_rows["0.9"]["empirical_coverage"],
            "coverage_95": interval_rows["0.95"]["empirical_coverage"],
            "mean_width_90": interval_rows["0.9"]["mean_width"],
            "mean_width_95": interval_rows["0.95"]["mean_width"],
            "median_width_90": interval_rows["0.9"]["median_width"],
            "median_width_95": interval_rows["0.95"]["median_width"],
        })
        (out / f"{row.target_id}_{row.assay_id}_conformal.json").write_text(json.dumps(interval_rows, indent=2), encoding="utf-8")

    pd.DataFrame(rows).to_csv(report_dir / "TARGET_CONFORMAL_REPORT.csv", index=False)
    print(json.dumps({"rows": rows}, indent=2))


if __name__ == "__main__":
    main()
