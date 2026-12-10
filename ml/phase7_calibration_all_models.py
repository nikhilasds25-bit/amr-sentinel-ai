#!/usr/bin/env python3
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score, average_precision_score


def fp(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    return np.asarray(rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048), dtype=np.uint8)


def expected_calibration_error(y, probability, bins=10):
    y = np.asarray(y)
    p = np.asarray(probability)
    edges = np.linspace(0.0, 1.0, bins + 1)
    ece = 0.0
    curve = []
    for i in range(bins):
        mask = (p >= edges[i]) & (p < edges[i + 1] if i < bins - 1 else p <= edges[i + 1])
        if mask.any():
            observed = float(np.mean(y[mask]))
            mean_probability = float(np.mean(p[mask]))
            ece += float(mask.mean()) * abs(observed - mean_probability)
            curve.append({"bin_low": float(edges[i]), "bin_high": float(edges[i + 1]), "count": int(mask.sum()), "observed_fraction": observed, "mean_probability": mean_probability})
    return float(ece), curve


def evaluate(name, probability, y_test):
    probability = np.clip(np.asarray(probability), 1e-7, 1 - 1e-7)
    pred = (probability >= 0.5).astype(int)
    ece, curve = expected_calibration_error(y_test, probability)
    return {
        "brier_score": float(brier_score_loss(y_test, probability)),
        "log_loss": float(log_loss(y_test, probability, labels=[0, 1])),
        "ece": ece,
        "roc_auc": float(roc_auc_score(y_test, probability)),
        "pr_auc": float(average_precision_score(y_test, probability)),
        "reliability_curve": curve,
    }


def main():
    out = Path("models/phase7/calibration")
    report_dir = Path("reports/phase7")
    out.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    split = pd.read_csv("data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv")
    X = np.vstack(split["canonical_smiles"].map(fp).tolist())
    y = split["label"].to_numpy(dtype=int)
    train = split["partition"].eq("train").to_numpy()
    val = split["partition"].eq("validation").to_numpy()
    test = split["partition"].eq("test").to_numpy()

    models = {}
    for name in ("random_forest", "xgboost"):
        artifact = Path("models/phase4") / f"phase4_ames_{name}.joblib"
        if not artifact.exists():
            continue
        model = joblib.load(artifact)
        raw_val = model.predict_proba(X[val])[:, 1]
        raw_test = model.predict_proba(X[test])[:, 1]
        platt = LogisticRegression(max_iter=1000).fit(raw_val.reshape(-1, 1), y[val])
        isotonic = IsotonicRegression(out_of_bounds="clip").fit(raw_val, y[val])
        platt_test = platt.predict_proba(raw_test.reshape(-1, 1))[:, 1]
        isotonic_test = isotonic.predict(raw_test)
        joblib.dump(platt, out / f"{name}_platt.joblib")
        joblib.dump(isotonic, out / f"{name}_isotonic.joblib")
        models[name] = {
            "raw": evaluate(name, raw_test, y[test]),
            "platt": evaluate(name, platt_test, y[test]),
            "isotonic": evaluate(name, isotonic_test, y[test]),
        }

    chemberta_report_path = Path("models/phase5/CHEMBERTA_PHASE5_REPORT.json")
    chemberta = {}
    if chemberta_report_path.exists():
        chemberta = json.loads(chemberta_report_path.read_text(encoding="utf-8"))

    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "test_used_for_calibration": False,
        "calibration_partition": "validation",
        "test_partition": "test",
        "models": models,
        "gcn_gat": "unavailable: GNN outputs are not registered as trained validation-sampled raw probability arrays",
        "chemberta": "frozen classification metrics available; validation-fitted Platt/isotonic not registered",
        "chemberta_phase5_metrics": chemberta.get("ames", {}),
    }
    (out / "PHASE7_AMES_CALIBRATION.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
