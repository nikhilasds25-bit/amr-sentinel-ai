#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from torch_geometric.explain import Explainer, GNNExplainer
from torch_geometric.nn import GCNConv, BatchNorm, global_mean_pool
from torch import nn

from phase4_train_gnn import GCN, GAT
from phase4_graph_pipeline import smiles_to_graph


class ExplanationGCN(nn.Module):
    def __init__(self, checkpoint):
        super().__init__()
        self.conv1 = GCNConv(8, 64)
        self.bn1 = BatchNorm(64)
        self.conv2 = GCNConv(64, 64)
        self.bn2 = BatchNorm(64)
        self.dropout = nn.Dropout(0.20)
        self.head = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 1))
        self.load_state_dict(checkpoint)

    def forward(self, x, edge_index, batch=None):
        if batch is None:
            batch = torch.zeros(x.size(0), dtype=torch.long, device=x.device)
        x = torch.relu(self.bn1(self.conv1(x, edge_index)))
        x = torch.relu(self.bn2(self.conv2(x, edge_index)))
        x = global_mean_pool(x, batch)
        return self.head(self.dropout(x)).squeeze(-1)


def mask_edges(graph, edge_mask, keep_top=True, fraction=0.20):
    edge_mask = np.asarray(edge_mask)
    if edge_mask.size == 0:
        return graph.edge_index
    k = max(1, int(len(edge_mask) * fraction))
    order = np.argsort(edge_mask)[::-1 if keep_top else 1]
    keep = set(order[:k].tolist())
    mask = np.ones(len(edge_mask), dtype=bool)
    if keep_top:
        mask[list(keep)] = False
    else:
        mask[list(keep)] = True
    edge_index = graph.edge_index[:, mask]
    return edge_index


def main():
    out = Path("models/phase6/graph_explanations")
    out.mkdir(parents=True, exist_ok=True)
    report_out = Path("reports/phase6")
    report_out.mkdir(parents=True, exist_ok=True)
    graph = smiles_to_graph("CC(=O)OC1=CC=CC=C1C(=O)O")
    if graph is None:
        raise RuntimeError("Could not construct graph")
    checkpoint = torch.load("models/phase4/phase4_ames_gcn.pt", map_location="cpu", weights_only=False)
    model = ExplanationGCN(checkpoint["state_dict"])
    model.eval()

    explainer = Explainer(
        model=model,
        algorithm=GNNExplainer(epochs=20),
        explanation_type="phenomenon",
        node_mask_type="attributes",
        edge_mask_type="object",
        model_config={"mode": "binary_classification", "task_level": "graph", "return_type": "raw"},
    )
    try:
        explanation = explainer(
            graph.x,
            graph.edge_index,
            target=torch.tensor([0]),
            batch=torch.zeros(graph.num_nodes, dtype=torch.long),
        )
        node_mask = np.ascontiguousarray(explanation.node_mask.detach().cpu().numpy().copy()) if explanation.node_mask is not None else np.zeros((graph.num_nodes, 8), dtype=np.float64)
        edge_mask = np.ascontiguousarray(explanation.edge_mask.detach().cpu().numpy().copy()) if explanation.edge_mask is not None else np.zeros(graph.num_edges, dtype=np.float64)
        batch = torch.zeros(graph.num_nodes, dtype=torch.long)
        original = float(model(graph.x, graph.edge_index, batch).item())
        perturbed_graph = graph.clone()
        node_order = np.argsort(np.abs(node_mask).mean(axis=1))[::-1]
        k = max(1, int(len(node_order) * 0.20))
        perturbed_x = graph.x.clone()
        perturbed_x[node_order[:k]] = 0
        perturbed_graph.x = perturbed_x
        perturbed = float(model(perturbed_graph.x, perturbed_graph.edge_index, batch).item())
        stability = bool(np.isfinite(node_mask).all() and np.isfinite(edge_mask).all())
        report = {
            "status": "attached" if stability else "unavailable",
            "method": "PyTorch Geometric GNNExplainer",
            "model": "phase4/phase4_ames_gcn.pt",
            "node_mask_shape": list(node_mask.shape),
            "edge_mask_shape": list(edge_mask.shape),
            "node_mask_finite": bool(np.isfinite(node_mask).all()),
            "edge_mask_finite": bool(np.isfinite(edge_mask).all()),
            "original_output": original,
            "top_20_percent_nodes_removed_output": perturbed,
            "absolute_output_change": abs(perturbed - original),
            "top_node_indices": node_order[:k].tolist(),
            "top_edge_indices": np.argsort(edge_mask)[::-1][:max(1, int(len(edge_mask) * 0.20))].tolist(),
            "stability_across_configuration": "not_repeated; single configuration",
            "validation": "finite masks and perturbation recorded",
        }
        (out / "ames_gcn_gnnexplainer.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
    except Exception as exc:
        report = {
            "status": "unavailable",
            "method": "PyTorch Geometric GNNExplainer",
            "reason": str(exc),
            "node_mask_finite": None,
            "edge_mask_finite": None,
            "perturbation_validation": "not_completed",
        }
        (out / "ames_gcn_gnnexplainer.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
