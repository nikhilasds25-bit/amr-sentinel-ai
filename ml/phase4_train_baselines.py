#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    recall_score,
    r2_score,
    roc_auc_score,
)
from scipy.stats import pearsonr, spearmanr
from xgboost import XGBClassifier, XGBRegressor


def fingerprint(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    return np.asarray(rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048), dtype=np.uint8)


def ic50_features(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    from rdkit.Chem import Descriptors, Lipinski, QED, rdMolDescriptors
    fp = list(rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048))
    desc = [
        Descriptors.MolWt(mol), Descriptors.MolLogP(mol), rdMolDescriptors.CalcTPSA(mol),
        Lipinski.NumHDonors(mol), Lipinski.NumHAcceptors(mol), Lipinski.NumRotatableBonds(mol),
        mol.GetRingInfo().NumRings(), rdMolDescriptors.CalcNumAromaticRings(mol),
        Chem.GetFormalCharge(mol), float(QED.qed(mol)),
    ]
    return np.asarray(fp + desc, dtype=np.float64)


def train_ames(out):
    split = pd.read_csv("data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv")
    X = np.vstack(split["canonical_smiles"].map(fingerprint).tolist())
    y = split["label"].to_numpy(dtype=int)
    train = split["partition"].eq("train").to_numpy()
    val = split["partition"].eq("validation").to_numpy()
    test = split["partition"].eq("test").to_numpy()
    reports = {}
    models = {
        "random_forest": RandomForestClassifier(n_estimators=50, random_state=42, class_weight="balanced", n_jobs=-1),
        "xgboost": XGBClassifier(n_estimators=50, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=42, n_jobs=-1),
    }
    for name, model in models.items():
        model.fit(X[train | val], y[train | val])
        prob = model.predict_proba(X[test])[:, 1]
        pred = (prob >= 0.5).astype(int)
        tn, fp, fn, tp = confusion_matrix(y[test], pred, labels=[0, 1]).ravel()
        reports[name] = {
            "roc_auc": float(roc_auc_score(y[test], prob)),
            "pr_auc": float(average_precision_score(y[test], prob)),
            "accuracy": float(accuracy_score(y[test], pred)),
            "precision": float(precision_score(y[test], pred, zero_division=0)),
            "recall": float(recall_score(y[test], pred, zero_division=0)),
            "f1": float(f1_score(y[test], pred)),
            "sensitivity": float(recall_score(y[test], pred, pos_label=1)),
            "specificity": float(recall_score(y[test], pred, pos_label=0)),
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
            "test_sample_ids": split.loc[test, "sample_id"].tolist(),
        }
        joblib.dump(model, out / f"phase4_ames_{name}.joblib")
    (out / "AMES_PHASE4_BASELINES.json").write_text(json.dumps(reports, indent=2), encoding="utf-8")
    return reports


def train_ic50(out):
    split = pd.read_csv("data/splits/phase4/IC50_SCAFFOLD_SPLIT_V2.csv")
    X = np.vstack(split["canonical_smiles"].map(ic50_features).tolist())
    y = split["target_value"].to_numpy(dtype=float)
    train = split["partition"].eq("train").to_numpy()
    val = split["partition"].eq("validation").to_numpy()
    test = split["partition"].eq("test").to_numpy()
    reports = {}
    models = {
        "random_forest": RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1),
        "xgboost": XGBRegressor(n_estimators=100, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=-1),
    }
    for name, model in models.items():
        model.fit(X[train | val], y[train | val])
        pred = model.predict(X[test])
        reports[name] = {
            "mae": float(mean_absolute_error(y[test], pred)),
            "rmse": float(mean_squared_error(y[test], pred) ** 0.5),
            "r2": float(r2_score(y[test], pred)),
            "pearson": float(pearsonr(y[test], pred).statistic),
            "spearman": float(spearmanr(y[test], pred).statistic),
            "test_sample_ids": split.loc[test, "sample_id"].tolist(),
        }
        joblib.dump(model, out / f"phase4_ic50_{name}.joblib")
    (out / "IC50_PHASE4_BASELINES.json").write_text(json.dumps(reports, indent=2), encoding="utf-8")
    return reports


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="models/phase4")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    ames = train_ames(out)
    ic50 = train_ic50(out)
    print(json.dumps({"ames": ames, "ic50": ic50}, indent=2))


if __name__ == "__main__":
    main()
