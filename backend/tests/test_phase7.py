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
    assert data["status"] == "blocked_no_independent_unseen_scaffold_data"
    assert data["independent_validation_status"] == "not_validated"


def test_phase7_target_conformal_split_statuses():
    response = client.get("/api/v1/phase7/target-conformal")
    assert response.status_code == 200
    data = response.json()
    cohorts = data["cohorts"]
    assert len(cohorts) >= 13
    assert data["status"] == "insufficient_calibration"
    assert data["finite_sample_requirements"]["90_percent_minimum_calibration_observations"] == 9
    assert data["finite_sample_requirements"]["95_percent_minimum_calibration_observations"] == 19
    assert sum(row["status"] == "available" for row in cohorts) == 0
    assert sum(row["status"] == "PARTIAL" for row in cohorts) == 0
    assert sum(row["status"] == "INSUFFICIENT_CALIBRATION" for row in cohorts) == 13
    five_point = next(row for row in cohorts if row["target_id"] == "CHEMBL372" and row["assay_id"] == "CHEMBL764816")
    assert five_point["calibration_count"] == 5
    assert five_point["coverage_90_status"] == "INSUFFICIENT_CALIBRATION"
    assert five_point["coverage_95_status"] == "INSUFFICIENT_CALIBRATION"
    assert five_point.get("coverage_90") is None
    assert five_point.get("coverage_95") is None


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


def test_finite_sample_conformal_order_statistic_requirements():
    from ml.conformal_utils import finite_sample_conformal_quantile, minimum_calibration_size

    assert minimum_calibration_size(0.90) == 9
    assert minimum_calibration_size(0.95) == 19
    assert finite_sample_conformal_quantile([1, 2, 3, 4, 5], 0.90)["available"] is False
    assert finite_sample_conformal_quantile(list(range(1, 10)), 0.90)["quantile"] == 9.0
    assert finite_sample_conformal_quantile(list(range(1, 19)), 0.95)["available"] is False
    assert finite_sample_conformal_quantile(list(range(1, 20)), 0.95)["quantile"] == 19.0
