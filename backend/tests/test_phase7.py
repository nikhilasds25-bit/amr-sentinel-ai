import json
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from app.main import app


ROOT = Path(__file__).resolve().parents[2]
client = TestClient(app)


def test_phase7_external_report_is_honest():
    response = client.get("/api/v1/phase7/external-validation")
    assert response.status_code == 200
    data = response.json()
    assert data["candidate_exact_records"] >= 0
    assert data["external_metrics"] == {}
    assert data["novel_unseen_scaffold_records"] == 0


def test_phase7_target_conformal_split_statuses():
    response = client.get("/api/v1/phase7/target-conformal")
    assert response.status_code == 200
    cohorts = response.json()["cohorts"]
    assert len(cohorts) >= 13
    assert sum(row["status"] == "available" for row in cohorts) == 1
    assert sum(row["status"] == "INSUFFICIENT_CALIBRATION" for row in cohorts) == 12


def test_phase7_calibration_and_gnn_status():
    calibration = client.get("/api/v1/phase7/calibration")
    assert calibration.status_code == 200
    data = calibration.json()
    assert data["test_used_for_calibration"] is False
    assert data["calibration_partition"] == "validation"
    assert "random_forest" in data["models"]
    assert "xgboost" in data["models"]

    gnn = client.get("/api/v1/phase7/gnn-explainer")
    assert gnn.status_code == 200
    assert gnn.json()["status"] == "unavailable"
    assert gnn.json()["node_mask_finite"] is None


def test_phase7_external_overlap_csv_exists():
    overlap = ROOT / "reports/phase7/PHASE7_EXTERNAL_IC50_CANDIDATES.csv"
    assert overlap.exists()
    frame = pd.read_csv(overlap)
    assert len(frame) == 500
    assert frame["previous_seen_compound"].all()
    assert frame["previous_seen_scaffold"].all()
