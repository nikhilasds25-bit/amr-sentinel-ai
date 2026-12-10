import json
import sys
from pathlib import Path

import pandas as pd
import torch

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "ml"))

from app.main import app
from phase4_graph_pipeline import smiles_to_graph


client = TestClient(app)


def test_phase4_split_no_leakage():
    report = json.loads((ROOT / "data/splits/phase4/SPLIT_VALIDATION_REPORT.json").read_text())
    assert report["ames"]["passed"]
    assert report["ic50"]["passed"]

    ames = pd.read_csv(ROOT / "data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv")
    ic50 = pd.read_csv(ROOT / "data/splits/phase4/IC50_SCAFFOLD_SPLIT_V2.csv")

    for frame in (ames, ic50):
        assert frame["sample_id"].isna().sum() == 0
        assert set(frame["partition"]) <= {"train", "validation", "test"}
        assert frame.groupby("partition")["canonical_smiles"].nunique().sum() > 0
        grouped = frame.groupby("partition")["scaffold"].apply(set)
        assert not grouped["train"] & grouped["validation"]
        assert not grouped["train"] & grouped["test"]
        assert not grouped["validation"] & grouped["test"]


def test_phase4_registry_and_artifacts():
    registry = json.loads((ROOT / "models/model_registry.json").read_text())
    phase4 = [m for m in registry["models"] if "_PHASE4_" in m["task_id"]]
    assert len(phase4) == 8
    for model in phase4:
        artifact = ROOT / model["artifact_path"]
        assert artifact.exists()


def test_molecular_graph_preprocessing():
    graph = smiles_to_graph("CC(=O)OC1=CC=CC=C1C(=O)O")
    assert graph is not None
    assert graph.x.shape[1] == 8
    assert graph.edge_attr.shape[1] == 5


def test_gnn_artifacts_load_and_all_aliases_infer():
    for artifact_name in ("phase4_ames_gcn.pt", "phase4_ames_gat.pt", "phase4_ic50_gcn.pt", "phase4_ic50_gat.pt"):
        checkpoint = torch.load(ROOT / "models/phase4" / artifact_name, map_location="cpu", weights_only=False)
        assert checkpoint["node_feature_dimension"] == 8

    for route in ("ames-gcn", "ames-gat", "ic50-gcn", "ic50-gat"):
        response = client.post(
            f"/api/v1/predictions/{route}",
            json={"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O", "explain": True},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["provenance"] == "predicted"
        assert data["explanation"]["status"] in {"not_implemented", "attached", "unavailable"}
