#!/usr/bin/python3
"""Train protein-target IC50 baseline models from an explicit curated CSV."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors, Lipinski, QED, rdMolDescriptors
from rdkit.Chem.Scaffolds import MurckoScaffold
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor
from feature_pipeline import DESCRIPTOR_NAMES, ic50_features


def scaffold(smiles: str) -> str:
    mol = Chem.MolFromSmiles(smiles)
    return MurckoScaffold.MurckoScaffoldSmiles(mol=mol) if mol else ""


def features(smiles: str):
    return ic50_features(smiles)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", default="models")
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    source = Path(args.input)
    frame = pd.read_csv(source)
    required = {"smiles", "p_value", "endpoint", "target_id", "assay_id", "unit"}
    if not required.issubset(frame.columns):
        raise SystemExit(f"Input must contain: {sorted(required)}")
    if (frame["endpoint"] != "PROTEIN_TARGET_IC50").any():
        raise SystemExit("Refusing to train: dataset contains an endpoint other than PROTEIN_TARGET_IC50")
    frame = frame.loc[frame["p_value"].notna() & np.isfinite(frame["p_value"].astype(float))].copy()
    frame["canonical_smiles"] = frame["smiles"].map(
        lambda value: Chem.MolToSmiles(Chem.MolFromSmiles(str(value)), canonical=True, isomericSmiles=False)
    )
    frame = frame.drop_duplicates(subset=["canonical_smiles", "target_id", "assay_id"]).copy()
    frame = frame.drop(columns=["canonical_smiles"])
    frame["scaffold"] = frame["smiles"].map(scaffold)
    groups = frame["scaffold"].unique().tolist()
    rng = np.random.default_rng(args.seed)
    rng.shuffle(groups)
    test_groups = set(groups[: max(1, int(len(groups) * args.test_size))])
    test_mask = frame["scaffold"].isin(test_groups)

    X = np.vstack(frame["smiles"].map(features).tolist())
    y = frame["p_value"].astype(float).to_numpy()
    train_mask = ~test_mask.to_numpy()
    X_train, X_test = X[train_mask], X[test_mask.to_numpy()]
    y_train, y_test = y[train_mask], y[test_mask.to_numpy()]
    if not len(X_train) or not len(X_test):
        raise SystemExit("Scaffold split produced an empty partition")

    models = {
        "random_forest": RandomForestRegressor(n_estimators=100, random_state=args.seed, n_jobs=-1),
        "xgboost": XGBRegressor(n_estimators=100, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, random_state=args.seed, n_jobs=-1),
    }
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    reports = {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        prediction = model.predict(X_test)
        reports[name] = {
            "mae": float(mean_absolute_error(y_test, prediction)),
            "rmse": float(mean_squared_error(y_test, prediction) ** 0.5),
            "r2": float(r2_score(y_test, prediction)),
        }
        joblib.dump(model, out_dir / f"protein_target_ic50_{name}_scaffold.joblib")

    best_name = min(reports, key=lambda name: reports[name]["rmse"])
    artifact = out_dir / f"protein_target_ic50_{best_name}_scaffold.joblib"
    np.savez(out_dir / "protein_target_ic50_scaffold_split_indices.npz",
             train=np.flatnonzero(train_mask), test=np.flatnonzero(test_mask.to_numpy()))
    try:
        import shap
        explainer = shap.TreeExplainer(models[best_name])
        shap_values = explainer.shap_values(
            X_test[: min(200, len(X_test))],
            check_additivity=False,
        )
        np.save(out_dir / "protein_target_ic50_shap_values.npy", np.asarray(shap_values))
    except Exception as exc:
        (out_dir / "protein_target_ic50_shap_status.json").write_text(
            json.dumps({"status": "failed", "error": str(exc)}), encoding="utf-8"
        )
    report = {
        "task_id": "PROTEIN_TARGET_IC50_REGRESSION",
        "dataset": {"name": "Curated ChEMBL protein-target exact IC50", "source": "ChEMBL", "source_url": "https://www.ebi.ac.uk/chembl/", "input_sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "rows": int(len(frame))},
        "preprocessing": {"fingerprint": "Morgan", "radius": 2, "n_bits": 2048, "descriptors": ["MolWt", "MolLogP", "TPSA", "HBD", "HBA", "RotatableBonds", "RingCount", "AromaticRingCount", "FormalCharge", "QED"], "rdkit_version": rdBase.rdkitVersion, "target": "pIC50"},
        "split": {"type": "Bemis-Murcko scaffold", "seed": args.seed, "test_size": args.test_size, "train_rows": int(train_mask.sum()), "test_rows": int(test_mask.sum())},
        "software": {"python": platform.python_version()},
        "models": reports,
        "selected_model": best_name,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    (out_dir / "protein_target_ic50_validation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    registry_path = out_dir / "model_registry.json"
    entry = {
        "task_id": "PROTEIN_TARGET_IC50_REGRESSION",
        "model_id": f"protein-target-ic50-{best_name}-scaffold-v1",
        "status": "available",
        "endpoint": "regression",
        "target_unit": "pIC50",
        "artifact_path": str(artifact),
        "artifact_sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
        "dataset": report["dataset"],
        "validation": reports[best_name],
        "split": report["split"],
        "preprocessing": report["preprocessing"],
        "disclaimer": "Protein-target binding or inhibition assay result; not antibacterial growth-inhibition IC50."
    }
    existing = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else {"schema_version": "1.0", "models": []}
    existing["models"] = [model for model in existing.get("models", []) if model.get("task_id") != entry["task_id"]] + [entry]
    registry = existing
    registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
