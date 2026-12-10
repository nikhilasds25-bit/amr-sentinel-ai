#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy.stats import pearsonr, spearmanr
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from torch import nn
from torch_geometric.loader import DataLoader
from torch_geometric.nn import GATv2Conv, BatchNorm, GCNConv, global_mean_pool

from phase4_graph_pipeline import smiles_to_graph


class GCN(nn.Module):
    def __init__(self, regression=False):
        super().__init__()
        self.conv1 = GCNConv(8, 64)
        self.bn1 = BatchNorm(64)
        self.conv2 = GCNConv(64, 64)
        self.bn2 = BatchNorm(64)
        self.dropout = nn.Dropout(0.20)
        self.head = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 1))

    def forward(self, data):
        x = torch.relu(self.bn1(self.conv1(data.x, data.edge_index)))
        x = torch.relu(self.bn2(self.conv2(x, data.edge_index)))
        x = global_mean_pool(x, data.batch)
        return self.head(self.dropout(x)).squeeze(-1)


class GAT(nn.Module):
    def __init__(self, regression=False):
        super().__init__()
        self.conv1 = GATv2Conv(8, 32, heads=2, concat=True)
        self.bn1 = BatchNorm(64)
        self.conv2 = GATv2Conv(64, 32, heads=1, concat=False)
        self.bn2 = BatchNorm(32)
        self.dropout = nn.Dropout(0.20)
        self.head = nn.Sequential(nn.Linear(32, 32), nn.ReLU(), nn.Linear(32, 1))

    def forward(self, data):
        x = torch.relu(self.bn1(self.conv1(data.x, data.edge_index)))
        x = torch.relu(self.bn2(self.conv2(x, data.edge_index)))
        x = global_mean_pool(x, data.batch)
        return self.head(self.dropout(x)).squeeze(-1)


def make_graphs(frame):
    graphs = []
    missing = 0
    for row in frame.itertuples(index=False):
        smiles = getattr(row, "canonical_smiles")
        sample_id = getattr(row, "sample_id")
        if hasattr(row, "label"):
            target = float(getattr(row, "label"))
        else:
            target = float(getattr(row, "target_value"))
        graph = smiles_to_graph(smiles, target, sample_id)
        if graph is None:
            missing += 1
        else:
            graphs.append(graph)
    return graphs, missing


def train_task(task, split_path, out, epochs, batch_size, seed):
    torch.manual_seed(seed)
    np.random.seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    frame = pd.read_csv(split_path)
    train_frame = frame.loc[frame["partition"].eq("train")]
    val_frame = frame.loc[frame["partition"].eq("validation")]
    test_frame = frame.loc[frame["partition"].eq("test")]
    train_graphs, train_missing = make_graphs(train_frame)
    val_graphs, val_missing = make_graphs(val_frame)
    test_graphs, test_missing = make_graphs(test_frame)

    scaler_mean = scaler_std = None
    if task == "ic50":
        values = np.asarray([float(g.y.item()) for g in train_graphs], dtype=np.float64)
        scaler_mean = float(values.mean())
        scaler_std = float(values.std() if values.std() > 1e-8 else 1.0)
        for graph in train_graphs + val_graphs + test_graphs:
            graph.y = torch.tensor([(float(graph.y.item()) - scaler_mean) / scaler_std], dtype=torch.float)

    train_loader = DataLoader(train_graphs, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_graphs, batch_size=batch_size, shuffle=False)
    test_loader = DataLoader(test_graphs, batch_size=batch_size, shuffle=False)

    histories = {"train_loss": [], "validation_loss": []}
    results = {}
    for architecture_name, architecture in (("gcn", GCN), ("gat", GAT)):
        torch.manual_seed(seed)
        model = architecture(regression=task == "ic50").to(device)
        optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
        if task == "ames":
            labels = np.asarray([float(g.y.item()) for g in train_graphs])
            positive = labels.sum()
            negative = len(labels) - positive
            pos_weight = torch.tensor([negative / positive if positive else 1.0], dtype=torch.float, device=device)
            criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
        else:
            criterion = nn.MSELoss()
        best_loss = float("inf")
        best_state = None
        patience = 5
        stale = 0
        best_epoch = 0
        started = time.time()
        for epoch in range(1, epochs + 1):
            model.train()
            train_losses = []
            for batch in train_loader:
                batch = batch.to(device)
                optimizer.zero_grad()
                output = model(batch)
                loss = criterion(output, batch.y.view(-1).to(device))
                loss.backward()
                optimizer.step()
                train_losses.append(float(loss.item()))
            model.eval()
            val_losses = []
            with torch.no_grad():
                for batch in val_loader:
                    batch = batch.to(device)
                    loss = criterion(model(batch), batch.y.view(-1).to(device))
                    val_losses.append(float(loss.item()))
            train_loss = float(np.mean(train_losses))
            val_loss = float(np.mean(val_losses))
            histories["train_loss"].append(train_loss)
            histories["validation_loss"].append(val_loss)
            if val_loss < best_loss:
                best_loss = val_loss
                best_state = {key: value.detach().cpu() for key, value in model.state_dict().items()}
                best_epoch = epoch
                stale = 0
            else:
                stale += 1
            if stale >= patience:
                break

        if best_state is None:
            raise RuntimeError(f"No best {architecture_name} state was produced")
        model.load_state_dict(best_state)
        model.eval()
        predictions = []
        targets = []
        started_inference = time.time()
        with torch.no_grad():
            for batch in test_loader:
                batch = batch.to(device)
                logits = model(batch).cpu().numpy()
                predictions.extend(logits.tolist())
                targets.extend(batch.y.view(-1).cpu().numpy().tolist())
        inference_seconds = time.time() - started_inference
        if task == "ames":
            probabilities = 1.0 / (1.0 + np.exp(-np.clip(np.asarray(predictions), -30, 30)))
            predicted = (probabilities >= 0.5).astype(int)
            actual = np.asarray(targets).astype(int)
            tn, fp, fn, tp = confusion_matrix(actual, predicted, labels=[0, 1]).ravel()
            metrics = {
                "roc_auc": float(roc_auc_score(actual, probabilities)),
                "pr_auc": float(average_precision_score(actual, probabilities)),
                "accuracy": float(accuracy_score(actual, predicted)),
                "precision": float(precision_score(actual, predicted, zero_division=0)),
                "recall": float(recall_score(actual, predicted, zero_division=0)),
                "f1": float(f1_score(actual, predicted)),
                "sensitivity": float(recall_score(actual, predicted, pos_label=1)),
                "specificity": float(recall_score(actual, predicted, pos_label=0)),
                "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
            }
        else:
            actual_scaled = np.asarray(targets)
            pred_scaled = np.asarray(predictions)
            actual = actual_scaled * scaler_std + scaler_mean
            predicted = pred_scaled * scaler_std + scaler_mean
            metrics = {
                "mae": float(mean_absolute_error(actual, predicted)),
                "rmse": float(mean_squared_error(actual, predicted) ** 0.5),
                "r2": float(r2_score(actual, predicted)),
                "pearson": float(pearsonr(actual, predicted).statistic),
                "spearman": float(spearmanr(actual, predicted).statistic),
            }
        artifact = out / f"phase4_{task}_{architecture_name}.pt"
        torch.save({
            "state_dict": best_state,
            "architecture": architecture_name,
            "task": task,
            "seed": seed,
            "scaler_mean": scaler_mean,
            "scaler_std": scaler_std,
            "node_feature_dimension": 8,
            "edge_feature_dimension": 5,
        }, artifact)
        history = out / f"phase4_{task}_{architecture_name}_history.json"
        history.write_text(json.dumps({
            "task": task,
            "architecture": architecture_name,
            "seed": seed,
            "device": str(device),
            "epochs_requested": epochs,
            "epochs_completed": epoch,
            "best_validation_epoch": best_epoch,
            "train_loss": histories["train_loss"],
            "validation_loss": histories["validation_loss"],
            "training_seconds": float(time.time() - started),
            "inference_seconds": inference_seconds,
            "missing_train_graphs": train_missing,
            "missing_validation_graphs": val_missing,
            "missing_test_graphs": test_missing,
        }, indent=2), encoding="utf-8")
        results[architecture_name] = {
            "metrics": metrics,
            "artifact": str(artifact),
            "history": str(history),
            "test_sample_ids": test_frame.loc[test_frame["canonical_smiles"].notna(), "sample_id"].tolist(),
        }
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="models/phase4")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "torch": torch.__version__,
        "torch_geometric": __import__("torch_geometric").__version__,
        "cuda_available": torch.cuda.is_available(),
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "hardware": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU-only environment",
        "seed": args.seed,
        "epochs": args.epochs,
        "batch_size": args.batch_size,
    }
    report["ames"] = train_task("ames", "data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv", out, args.epochs, args.batch_size, args.seed)
    report["ic50"] = train_task("ic50", "data/splits/phase4/IC50_SCAFFOLD_SPLIT_V2.csv", out, args.epochs, args.batch_size, args.seed)
    (out / "PHASE4_GNN_REPORT.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
