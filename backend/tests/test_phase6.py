import json
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from app.main import app


ROOT = Path(__file__).resolve().parents[2]
client = TestClient(app)


def test_phase6_targets_and_supported_prediction():
    targets = client.get("/api/v1/phase6/targets")
    assert targets.status_code == 200
    records = targets.json()["targets"]
    assert len(records) >= 13

    target_id = records[0]["target_id"]
    detail = client.get(f"/api/v1/phase6/targets/{target_id}")
    assert detail.status_code == 200

    prediction = client.post(
        f"/api/v1/phase6/ic50/{target_id}",
        json={"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O", "model": "random_forest"},
    )
    assert prediction.status_code == 200
    data = prediction.json()
    assert data["status"] in {"available", "MODEL_UNAVAILABLE", "INSUFFICIENT_DATA"}
    if data["status"] == "available":
        assert data["prediction"]["unit"] == "pIC50"
        assert data["endpoint"] == "PROTEIN_TARGET_IC50"


def test_phase6_conformal_calibration_and_reliability():
    conformal = client.post(
        "/api/v1/phase6/conformal/ic50",
        json={"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O"},
    )
    assert conformal.status_code == 200
    assert conformal.json()["status"] == "unavailable"
    assert "heterogeneous protein targets" in conformal.json()["reason"]
    assert conformal.json()["finite_sample_requirements"]["90_percent_calibration_observations"] == 9
    assert conformal.json()["finite_sample_requirements"]["95_percent_calibration_observations"] == 19
    assert "intervals" not in conformal.json()

    calibration = client.post(
        "/api/v1/phase6/calibration/ames",
        json={"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O", "model": "random_forest"},
    )
    assert calibration.status_code == 200
    assert calibration.json()["test_used_for_calibration"] is False

    reliability = client.post(
        "/api/v1/phase6/reliability",
        json={"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O"},
    )
    assert reliability.status_code == 200
    assert reliability.json()["status"] in {"IN_DOMAIN", "BORDERLINE", "OUT_OF_DOMAIN"}


def test_phase6_external_gnn_and_model_comparison():
    external = client.get("/api/v1/phase6/external-validation")
    assert external.status_code == 200
    assert external.json()["status"] == "blocked"

    gnn = client.post(
        "/api/v1/phase6/explain/gnn",
        json={"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O"},
    )
    assert gnn.status_code == 200
    assert gnn.json()["status"] in {"attached", "unavailable"}

    comparison = client.get("/api/v1/phase6/model-comparison")
    assert comparison.status_code == 200
    assert comparison.json()["status"] == "available"


def test_phase6_artifacts_and_split_integrity():
    frame = pd.read_csv(ROOT / "reports/phase6/IC50_TARGET_MODEL_REPORT.csv")
    assert len(frame) >= 13
    for row in frame.itertuples(index=False):
        split = ROOT / "models/phase6/target_specific" / f"{row.target_id}_{row.assay_id}_split.csv"
        assert split.exists()
        split_frame = pd.read_csv(split)
        assert set(split_frame["partition"]) <= {"train", "validation", "calibration", "test"}
        groups = split_frame.groupby("partition")["scaffold"].apply(set)
        for left in ("train", "validation", "calibration", "test"):
            for right in ("train", "validation", "calibration", "test"):
                if left < right:
                    assert not groups[left] & groups[right]
