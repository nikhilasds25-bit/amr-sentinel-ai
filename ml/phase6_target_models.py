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
import torch
from rdkit import Chem
from rdkit.Chem import Descriptors, Lipinski, QED, rdMolDescriptors
from rdkit.Chem.Scaffolds import MurckoScaffold
from scipy.stats import pearsonr, spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from torch import nn
from torch_geometric.loader import DataLoader
from torch_geometric.nn import GCNConv, GATv2Conv, BatchNorm, global_mean_pool
from xgboost import XGBRegressor

from phase4_graph_pipeline import smiles_to_graph


def ic50_features(smiles):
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


class GCN(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv1 = GCNConv(8, 32)
        self.bn1 = BatchNorm(32)
        self.conv2 = GCNConv(32, 32)
        self.bn2 = BatchNorm(32)
        self.dropout = nn.Dropout(0.2)
        self.head = nn.Sequential(nn.Linear(32, 16), nn.ReLU(), nn.Linear(16, 1))

    def forward(self, data):
        x = torch.relu(self.bn1(self.conv1(data.x, data.edge_index)))
        x = torch.relu(self.bn2(self.conv2(x, data.edge_index)))
        x = global_mean_pool(x, data.batch)
        return self.head(self.dropout(x)).squeeze(-1)


class GAT(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv1 = GATv2Conv(8, 16, heads=2, concat=True)
        self.bn1 = BatchNorm(32)
        self.conv2 = GATv2Conv(32, 16, heads=1, concat=False)
        self.bn2 = BatchNorm(16)
        self.dropout = nn.Dropout(0.2)
        self.head = nn.Sequential(nn.Linear(16, 16), nn.ReLU(), nn.Linear(16, 1))

    def forward(self, data):
        x = torch.relu(self.bn1(self.conv1(data.x, data.edge_index)))
        x = torch.relu(self.bn2(self.conv2(x, data.edge_index)))
        x = global_mean_pool(x, data.batch)
        return self.head(self.dropout(x)).squeeze(-1)


def canonical(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    return Chem.MolToSmiles(mol, canonical=True, isomericSmiles=False) if mol else None


def group_split(frame, seed=42):
    frame = frame.copy()
    frame["canonical_smiles"] = frame["smiles"].map(canonical)
    frame = frame.dropna(subset=["canonical_smiles"]).drop_duplicates(["canonical_smiles", "assay_id"]).copy()
    frame["scaffold"] = frame["canonical_smiles"].map(
        lambda s: MurckoScaffold.MurckoScaffoldSmiles(mol=Chem.MolFromSmiles(s))
        if Chem.MolFromSmiles(s) else "ACYCLIC:" + s
    )
    groups = np.asarray(pd.Series(frame["scaffold"].tolist()).unique(), dtype=object)
    rng = np.random.default_rng(seed)
    rng.shuffle(groups)
    n = len(groups)
    if n < 10:
        return None
    train_n = int(n * 0.65)
    val_n = int(n * 0.10)
    cal_n = int(n * 0.10)
    train_n = max(1, train_n)
    val_n = max(1, val_n)
    cal_n = max(1, cal_n)
    if train_n + val_n + cal_n >= n:
        return None
    train_groups = set(groups[:train_n])
    val_groups = set(groups[train_n:train_n + val_n])
    cal_groups = set(groups[train_n + val_n:train_n + val_n + cal_n])
    test_groups = set(groups[train_n + val_n + cal_n:])
    frame["partition"] = frame["scaffold"].map(
        lambda s: "train" if s in train_groups else "validation" if s in val_groups else "calibration" if s in cal_groups else "test"
    )
    for left, right in (("train", "validation"), ("train", "calibration"), ("train", "test"), ("validation", "calibration"), ("validation", "test"), ("calibration", "test")):
        if set(frame.loc[frame.partition == left, "scaffold"]) & set(frame.loc[frame.partition == right, "scaffold"]):
            return None
    return frame


def train_gnn(name, frame, out, epochs=10, seed=42):
    graphs = []
    missing = 0
    for row in frame.itertuples(index=False):
        graph = smiles_to_graph(row.canonical_smiles, float(row.p_value), getattr(row, "source_record_id", name))
        if graph is None:
            missing += 1
        else:
            graphs.append(graph)
    train = [g for g, r in zip(graphs, frame.to_dict("records")) if r["partition"] == "train"]
    val = [g for g, r in zip(graphs, frame.to_dict("records")) if r["partition"] == "validation"]
    cal = [g for g, r in zip(graphs, frame.to_dict("records")) if r["partition"] == "calibration"]
    test = [g for g, r in zip(graphs, frame.to_dict("records")) if r["partition"] == "test"]
    if not train or not val or not test:
        return None
    train_values = np.asarray([float(g.y.item()) for g in train])
    mean = float(train_values.mean())
    std = float(train_values.std() or 1.0)
    for graph in train + val + cal + test:
        graph.y = torch.tensor([(float(graph.y.item()) - mean) / std], dtype=torch.float)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(seed)
    results = {}
    for architecture_name, architecture in (("gcn", GCN), ("gat", GAT)):
        model = architecture().to(device)
        optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
        criterion = nn.MSELoss()
        train_loader = DataLoader(train, batch_size=min(32, len(train)), shuffle=True)
        val_loader = DataLoader(val, batch_size=min(32, len(val)), shuffle=False)
        test_loader = DataLoader(test, batch_size=min(32, len(test)), shuffle=False)
        best = float("inf")
        best_state = None
        stale = 0
        for epoch in range(epochs):
            model.train()
            for batch in train_loader:
                batch = batch.to(device)
                optimizer.zero_grad()
                loss = criterion(model(batch), batch.y.view(-1))
                loss.backward()
                optimizer.step()
            model.eval()
            losses = []
            with torch.no_grad():
                for batch in val_loader:
                    batch = batch.to(device)
                    losses.append(float(criterion(model(batch), batch.y.view(-1)).item()))
            val_loss = float(np.mean(losses))
            if val_loss < best:
                best = val_loss
                best_state = {k: v.detach().cpu() for k, v in model.state_dict().items()}
                stale = 0
            else:
                stale += 1
            if stale >= 3:
                break
        if best_state is None:
            return None
        model.load_state_dict(best_state)
        model.eval()
        pred_scaled = []
        actual_scaled = []
        with torch.no_grad():
            for batch in test_loader:
                batch = batch.to(device)
                pred_scaled.extend(model(batch).cpu().numpy().tolist())
                actual_scaled.extend(batch.y.view(-1).cpu().numpy().tolist())
        pred = np.asarray(pred_scaled) * std + mean
        actual = np.asarray(actual_scaled) * std + mean
        if len(actual) < 2:
            continue
        metrics = {
            "mae": float(mean_absolute_error(actual, pred)),
            "rmse": float(mean_squared_error(actual, pred) ** 0.5),
            "r2": float(r2_score(actual, pred)),
            "pearson": float(pearsonr(actual, pred).statistic),
            "spearman": float(spearmanr(actual, pred).statistic),
        }
        artifact = out / f"{name}_{architecture_name}.pt"
        torch.save({"state_dict": best_state, "architecture": architecture_name, "task": "ic50", "target_id": name, "scaler_mean": mean, "scaler_std": std, "node_feature_dimension": 8, "edge_feature_dimension": 5}, artifact)
        results[architecture_name] = {"metrics": metrics, "artifact": str(artifact), "test_count": len(actual)}
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="models/phase6/target_specific")
    parser.add_argument("--epochs", type=int, default=10)
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    frame = pd.read_csv("data/processed/chembl_ic50.csv")
    frame = frame.loc[
        frame["relation"].eq("=")
        & frame["unit"].isin(["nM", "uM", "M", "mM", "pM"])
        & frame["p_value"].notna()
    ].copy()
    cohort_summary = pd.read_csv("reports/phase5/TARGET_SPECIFIC_COHORTS.csv")
    eligible = set(cohort_summary.loc[cohort_summary["eligible"] == True, "target_id"].astype(str))
    result_rows = []
    model_registry_entries = []
    for (target_id, organism, assay_id, assay_type), cohort in frame.groupby(["target_id", "organism", "assay_id", "assay_type"], dropna=False):
        target_id = str(target_id)
        if target_id not in eligible:
            continue
        compounds = cohort["compound_id"].nunique()
        canon = cohort["smiles"].map(canonical)
        scaffolds = set()
        for s in canon.dropna():
            scaffolds.add(MurckoScaffold.MurckoScaffoldSmiles(mol=Chem.MolFromSmiles(s)))
        if compounds < 30 or len(scaffolds) < 10:
            continue
        cohort = cohort.copy()
        cohort["canonical_smiles"] = canon
        split = group_split(cohort)
        if split is None:
            continue
        target_name = cohort["target_name"].dropna().iloc[0] if cohort["target_name"].notna().any() else target_id
        name = "".join(ch if ch.isalnum() or ch in "_-" else "_" for ch in f"{target_id}_{assay_id}")[:80]
        X = np.vstack(split["canonical_smiles"].map(ic50_features).tolist())
        y = split["p_value"].to_numpy(dtype=float)
        train = split["partition"].eq("train").to_numpy()
        val = split["partition"].eq("validation").to_numpy()
        cal = split["partition"].eq("calibration").to_numpy()
        test = split["partition"].eq("test").to_numpy()
        if not train.any() or not val.any() or not test.any():
            continue
        metrics = {}
        for model_name, model in (
            ("random_forest", RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)),
            ("xgboost", XGBRegressor(n_estimators=100, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=-1)),
        ):
            model.fit(X[train | val], y[train | val])
            pred = model.predict(X[test])
            actual = y[test]
            model_metrics = {
                "mae": float(mean_absolute_error(actual, pred)),
                "rmse": float(mean_squared_error(actual, pred) ** 0.5),
                "r2": float(r2_score(actual, pred)),
                "pearson": float(pearsonr(actual, pred).statistic),
                "spearman": float(spearmanr(actual, pred).statistic),
            }
            artifact = out / f"{name}_{model_name}.joblib"
            joblib.dump(model, artifact)
            metrics[model_name] = {"metrics": model_metrics, "artifact": str(artifact), "test_count": int(test.sum())}
        gnn_metrics = train_gnn(name, split, out, epochs=args.epochs)
        split_path = out / f"{name}_split.csv"
        split[["compound_id", "source_record_id", "canonical_smiles", "scaffold", "partition", "p_value", "target_id", "target_name", "organism", "assay_id", "assay_type", "relation", "unit"]].to_csv(split_path, index=False)
        split_hash = hashlib.sha256(split_path.read_bytes()).hexdigest()
        result_rows.append({
            "target_id": target_id,
            "target_name": target_name,
            "organism": organism,
            "assay_id": assay_id,
            "assay_type": assay_type,
            "compounds": int(compounds),
            "scaffolds": int(len(scaffolds)),
            "train_count": int(train.sum()),
            "validation_count": int(val.sum()),
            "calibration_count": int(cal.sum()),
            "test_count": int(test.sum()),
            "random_forest": json.dumps(metrics["random_forest"]["metrics"]),
            "xgboost": json.dumps(metrics["xgboost"]["metrics"]),
            "gcn": json.dumps(gnn_metrics["gcn"]["metrics"]) if gnn_metrics and "gcn" in gnn_metrics else "null",
            "gat": json.dumps(gnn_metrics["gat"]["metrics"]) if gnn_metrics and "gat" in gnn_metrics else "null",
            "split_sha256": split_hash,
            "status": "ELIGIBLE",
        })
    pd.DataFrame(result_rows).to_csv("reports/phase6/IC50_TARGET_MODEL_REPORT.csv", index=False)
    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "eligible_assay_cohorts": len(result_rows),
        "assay_compatibility": "target_id + organism + assay_id + assay_type",
        "minimum_rule": "30 compounds and 10 scaffolds plus isolated 65/10/10/15 partitions",
        "cohorts": result_rows,
    }
    (out / "TARGET_MODEL_REPORT.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
