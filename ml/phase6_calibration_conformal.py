#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import Descriptors, Lipinski, QED, rdMolDescriptors
from rdkit.Chem.Scaffolds import MurckoScaffold
from sklearn.calibration import CalibratedClassifierCV
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score, average_precision_score
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from xgboost import XGBClassifier, XGBRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from scipy.stats import pearsonr, spearmanr


def fp(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    return np.asarray(rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048), dtype=np.uint8)


def ic50_fp(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    fingerprint = list(rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048))
    descriptors = [
        Descriptors.MolWt(mol), Descriptors.MolLogP(mol), rdMolDescriptors.CalcTPSA(mol),
        Lipinski.NumHDonors(mol), Lipinski.NumHAcceptors(mol), Lipinski.NumRotatableBonds(mol),
        mol.GetRingInfo().NumRings(), rdMolDescriptors.CalcNumAromaticRings(mol),
        Chem.GetFormalCharge(mol), float(QED.qed(mol)),
    ]
    return np.asarray(fingerprint + descriptors, dtype=np.float64)


def ece(y_true, probability, bins=10):
    y = np.asarray(y_true)
    p = np.asarray(probability)
    edges = np.linspace(0.0, 1.0, bins + 1)
    total = len(p)
    result = 0.0
    for i in range(bins):
        mask = (p >= edges[i]) & (p < edges[i + 1] if i < bins - 1 else p <= edges[i + 1])
        if mask.any():
            result += np.sum(mask) / total * abs(np.mean(y[mask]) - np.mean(p[mask]))
    return float(result)


def reliability_curve(y_true, probability, bins=10):
    y = np.asarray(y_true)
    p = np.asarray(probability)
    edges = np.linspace(0.0, 1.0, bins + 1)
    rows = []
    for i in range(bins):
        mask = (p >= edges[i]) & (p < edges[i + 1] if i < bins - 1 else p <= edges[i + 1])
        if mask.any():
            rows.append({"bin_low": float(edges[i]), "bin_high": float(edges[i + 1]), "count": int(mask.sum()), "observed_fraction": float(np.mean(y[mask])), "mean_probability": float(np.mean(p[mask]))})
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="models/phase6")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    ames = pd.read_csv("data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv")
    X = np.vstack(ames["canonical_smiles"].map(fp).tolist())
    y = ames["label"].to_numpy(dtype=int)
    train_mask = ames["partition"].eq("train").to_numpy()
    val_mask = ames["partition"].eq("validation").to_numpy()
    test_mask = ames["partition"].eq("test").to_numpy()

    calibration_report = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "test_used_for_calibration": False, "models": {}}
    for name, model in {
        "random_forest": RandomForestClassifier(n_estimators=50, random_state=42, class_weight="balanced", n_jobs=-1),
        "xgboost": XGBClassifier(n_estimators=50, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=42, n_jobs=-1),
    }.items():
        model.fit(X[train_mask], y[train_mask])
        raw_val = model.predict_proba(X[val_mask])[:, 1]
        raw_test = model.predict_proba(X[test_mask])[:, 1]
        platt = LogisticRegression(max_iter=1000).fit(raw_val.reshape(-1, 1), y[val_mask])
        platt_test = platt.predict_proba(raw_test.reshape(-1, 1))[:, 1]
        isotonic = IsotonicRegression(out_of_bounds="clip").fit(raw_val, y[val_mask])
        isotonic_test = isotonic.predict(raw_test)
        model_report = {"raw": {}, "platt": {}, "isotonic": {}}
        for calibration_name, prob in (("raw", raw_test), ("platt", platt_test), ("isotonic", isotonic_test)):
            pred = (prob >= 0.5).astype(int)
            model_report[calibration_name] = {
                "brier_score": float(brier_score_loss(y[test_mask], prob)),
                "log_loss": float(log_loss(y[test_mask], prob, labels=[0, 1])),
                "ece": ece(y[test_mask], prob),
                "roc_auc": float(roc_auc_score(y[test_mask], prob)),
                "pr_auc": float(average_precision_score(y[test_mask], prob)),
                "reliability_curve": reliability_curve(y[test_mask], prob),
            }
        joblib.dump(platt, out / f"phase6_ames_{name}_platt.joblib")
        joblib.dump(isotonic, out / f"phase6_ames_{name}_isotonic.joblib")
        calibration_report["models"][name] = model_report
    (out / "AMES_PHASE6_CALIBRATION.json").write_text(json.dumps(calibration_report, indent=2), encoding="utf-8")

    ic50 = pd.read_csv("data/splits/phase4/IC50_SCAFFOLD_SPLIT_V2.csv")
    ic50["canonical_smiles"] = ic50["canonical_smiles"].astype(str)
    ic50["scaffold"] = ic50["canonical_smiles"].map(
        lambda s: MurckoScaffold.MurckoScaffoldSmiles(mol=Chem.MolFromSmiles(s))
        if Chem.MolFromSmiles(s) else "ACYCLIC:" + s
    )
    rng = np.random.default_rng(42)
    groups = np.asarray(pd.Series(ic50["scaffold"].tolist()).unique(), dtype=object)
    rng.shuffle(groups)
    n = len(groups)
    train_n = int(n * 0.65)
    val_n = int(n * 0.10)
    cal_n = int(n * 0.10)
    train_groups = set(groups[:train_n])
    val_groups = set(groups[train_n:train_n + val_n])
    calibration_groups = set(groups[train_n + val_n:train_n + val_n + cal_n])
    test_groups = set(groups[train_n + val_n + cal_n:])
    ic50["partition"] = ic50["scaffold"].map(
        lambda s: "train" if s in train_groups else "validation" if s in val_groups else "calibration" if s in calibration_groups else "test"
    )
    ic50.to_csv(out / "IC50_PHASE6_CONFORMAL_SPLIT.csv", index=False)
    Xic = np.vstack(ic50["canonical_smiles"].map(ic50_fp).tolist())
    yic = ic50["target_value"].to_numpy(dtype=float)
    train = ic50["partition"].eq("train").to_numpy()
    val = ic50["partition"].eq("validation").to_numpy()
    cal = ic50["partition"].eq("calibration").to_numpy()
    test = ic50["partition"].eq("test").to_numpy()

    model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    model.fit(Xic[train | val], yic[train | val])
    calibration_prediction = model.predict(Xic[cal])
    calibration_residual = np.abs(yic[cal] - calibration_prediction)
    test_prediction = model.predict(Xic[test])
    test_actual = yic[test]
    conformal = {}
    for coverage in (0.90, 0.95):
        quantile = float(np.quantile(calibration_residual, coverage))
        lower = test_prediction - quantile
        upper = test_prediction + quantile
        conformal[str(coverage)] = {
            "conformity_quantile": quantile,
            "coverage": float(np.mean((test_actual >= lower) & (test_actual <= upper))),
            "mean_interval_width": float(np.mean(upper - lower)),
            "median_interval_width": float(np.median(upper - lower)),
        }
    conformal_report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "method": "Split conformal absolute calibration residuals",
        "partitions": ic50["partition"].value_counts().to_dict(),
        "test_used_for_calibration": False,
        "coverage": conformal,
        "mae": float(mean_absolute_error(test_actual, test_prediction)),
        "rmse": float(mean_squared_error(test_actual, test_prediction) ** 0.5),
        "r2": float(r2_score(test_actual, test_prediction)),
        "pearson": float(pearsonr(test_actual, test_prediction).statistic),
        "spearman": float(spearmanr(test_actual, test_prediction).statistic),
        "calibration_quantile_count": int(len(calibration_residual)),
        "test_count": int(test.sum()),
        "limitation": "Coverage assumes exchangeability and is not guaranteed across scaffold or assay distribution shift.",
    }
    joblib.dump(model, out / "phase6_ic50_conformal_rf.joblib")
    (out / "IC50_PHASE6_CONFORMAL.json").write_text(json.dumps(conformal_report, indent=2), encoding="utf-8")
    print(json.dumps({"calibration": calibration_report, "conformal": conformal_report}, indent=2))


if __name__ == "__main__":
    main()
