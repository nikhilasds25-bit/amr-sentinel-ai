#!/usr/bin/env python3
"""Train Ames mutagenicity baselines with a Bemis-Murcko scaffold split.

Input CSV columns: smiles, label. Label must be 0/1. No metrics are fabricated.
"""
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
from rdkit.Chem import rdMolDescriptors
from rdkit.Chem.Scaffolds import MurckoScaffold
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    roc_auc_score,
    recall_score,
)
from xgboost import XGBClassifier
from feature_pipeline import morgan_features


def scaffold(smiles: str) -> str:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return ""
    return MurckoScaffold.MurckoScaffoldSmiles(mol=mol)


def features(smiles: str):
    return morgan_features(smiles)


def load_ames_csv(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    if {"smiles", "label"}.issubset(frame.columns):
        pass
    elif {"Drug", "Y"}.issubset(frame.columns):
        frame = frame.rename(columns={"Drug": "smiles", "Y": "label"})
    else:
        raise SystemExit("Input CSV must contain 'smiles/label' or TDC 'Drug/Y' columns")
    frame = frame.copy()
    frame["valid"] = frame["smiles"].map(lambda value: Chem.MolFromSmiles(str(value)) is not None)
    return frame.loc[frame["valid"]].drop(columns=["valid"]).copy()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", default="models")
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    source = Path(args.input)
    if not source.exists():
        raise SystemExit(f"Input file not found: {source}")
    frame = load_ames_csv(source)
    frame["canonical_smiles"] = frame["smiles"].map(
        lambda value: Chem.MolToSmiles(Chem.MolFromSmiles(str(value)), canonical=True, isomericSmiles=False)
    )
    frame = frame.drop_duplicates(subset=["canonical_smiles"]).copy()
    frame = frame.drop(columns=["canonical_smiles"])
    frame["scaffold"] = frame["smiles"].map(scaffold)
    groups = frame["scaffold"].unique().tolist()
    rng = np.random.default_rng(args.seed)
    rng.shuffle(groups)
    test_groups = set(groups[: max(1, int(len(groups) * args.test_size))])
    test_mask = frame["scaffold"].isin(test_groups)
    train_mask = ~test_mask
    if not train_mask.any() or not test_mask.any():
        raise SystemExit("Scaffold split produced an empty train or test partition")

    X = np.vstack(frame["smiles"].map(features).tolist())
    y = frame["label"].astype(int).to_numpy()
    X_train, X_test = X[train_mask.to_numpy()], X[test_mask.to_numpy()]
    y_train, y_test = y[train_mask.to_numpy()], y[test_mask.to_numpy()]

    models = {
        "random_forest": RandomForestClassifier(n_estimators=50, random_state=args.seed, class_weight="balanced", n_jobs=-1),
        "xgboost": XGBClassifier(n_estimators=50, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=args.seed, n_jobs=-1),
    }
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    reports = {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        probability = model.predict_proba(X_test)[:, 1]
        prediction = (probability >= 0.5).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_test, prediction, labels=[0, 1]).ravel()
        sensitivity = recall_score(y_test, prediction, pos_label=1)
        specificity = recall_score(y_test, prediction, pos_label=0)
        reports[name] = {
            "roc_auc": float(roc_auc_score(y_test, probability)),
            "pr_auc": float(average_precision_score(y_test, probability)),
            "f1": float(f1_score(y_test, prediction)),
            "sensitivity": float(sensitivity),
            "specificity": float(specificity),
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        }
        joblib_path = out_dir / f"ames_{name}_scaffold.joblib"
        joblib.dump(model, joblib_path)

    best_name = max(reports, key=lambda name: reports[name]["roc_auc"])
    best_model = models[best_name]
    artifact = out_dir / f"ames_{best_name}_scaffold.joblib"
    sha = hashlib.sha256(artifact.read_bytes()).hexdigest()
    split_path = out_dir / "ames_scaffold_split_indices.npz"
    np.savez(split_path, train=np.flatnonzero(train_mask.to_numpy()), test=np.flatnonzero(test_mask.to_numpy()))

    try:
        import shap
        explainer = shap.TreeExplainer(best_model)
        shap_values = explainer.shap_values(
            X_test[: min(200, len(X_test))],
            check_additivity=False,
        )
        if hasattr(shap_values, "values"):
            values = shap_values.values
            if values.ndim == 3:
                values = values[:, :, 1]
            np.save(out_dir / "ames_shap_values.npy", values)
    except Exception as exc:
        (out_dir / "ames_shap_status.json").write_text(json.dumps({"status": "failed", "error": str(exc)}), encoding="utf-8")

    report = {
        "task_id": "AMES_MUTAGENICITY_CLASSIFICATION",
        "dataset": {"name": "TDC Ames", "source": "Therapeutics Data Commons", "source_url": "https://tdcommons.ai/benchmark/admet_group/21ames/", "input_sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "rows": int(len(frame))},
        "preprocessing": {"fingerprint": "Morgan", "radius": 2, "n_bits": 2048, "smiles_standardisation": "RDKit canonicalization", "rdkit_version": rdBase.rdkitVersion},
        "split": {"type": "Bemis-Murcko scaffold", "seed": args.seed, "test_size": args.test_size, "train_rows": int(train_mask.sum()), "test_rows": int(test_mask.sum())},
        "software": {"python": platform.python_version(), "xgboost": getattr(__import__("xgboost"), "__version__", "unknown")},
        "models": reports,
        "selected_model": best_name,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    (out_dir / "ames_validation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    registry_path = out_dir / "model_registry.json"
    entry = {
        "task_id": "AMES_MUTAGENICITY_CLASSIFICATION",
        "model_id": f"ames-{best_name}-scaffold-v1",
        "status": "available",
        "endpoint": "classification",
        "positive_label": "mutagenicity predicted",
        "negative_label": "mutagenicity not predicted",
        "decision_threshold": 0.5,
        "artifact_path": str(artifact),
        "artifact_sha256": sha,
        "dataset": report["dataset"],
        "validation": reports[best_name],
        "split": report["split"],
        "preprocessing": report["preprocessing"],
        "disclaimer": "Research screening only; not a mutagenicity or clinical safety determination."
    }
    existing = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else {"schema_version": "1.0", "models": []}
    existing["models"] = [model for model in existing.get("models", []) if model.get("task_id") != entry["task_id"]] + [entry]
    registry = existing
    registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
