import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.services.model_registry import get_task, public_registry, resolve_artifact_path


client = TestClient(app)


def test_windows_style_registry_artifact_path_resolves_on_posix():
    resolved = resolve_artifact_path(r"models\\ames_random_forest_scaffold.joblib")
    assert resolved.exists()
    assert resolved.name == "ames_random_forest_scaffold.joblib"


def test_lightweight_registry_exposes_only_demo_model(monkeypatch):
    monkeypatch.setenv("AMR_DEPLOYMENT_PROFILE", "lightweight")
    registry = public_registry()
    assert registry["deployment_profile"] == "lightweight"
    assert [m["model_id"] for m in registry["models"]] == [
        "ames-random_forest-scaffold-v1"
    ]
    assert get_task("AMES_MUTAGENICITY_CLASSIFICATION") is not None
    assert get_task("AMES_MUTAGENICITY_CLASSIFICATION_PHASE4_GCN") is None
    assert get_task("PROTEIN_TARGET_IC50_REGRESSION") is None


def test_target_cohort_requires_assay_when_target_has_multiple_assays(monkeypatch):
    monkeypatch.setenv("AMR_DEPLOYMENT_PROFILE", "lightweight")
    response = client.post(
        "/api/v1/phase6/ic50/CHEMBL372",
        json={"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O", "model": "random_forest"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "ASSAY_REQUIRED"


def test_target_specific_rf_inference_returns_sample_counts_and_warning(monkeypatch):
    monkeypatch.setenv("AMR_DEPLOYMENT_PROFILE", "lightweight")
    response = client.post(
        "/api/v1/phase6/ic50/CHEMBL372",
        json={
            "smiles": "CC(=O)OC1=CC=CC=C1C(=O)O",
            "assay_id": "CHEMBL764816",
            "model": "random_forest",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "available"
    assert data["scientific_status"] == "EXPLORATORY_LOW_SAMPLE"
    assert data["assay_id"] == "CHEMBL764816"
    assert data["cohort_counts"]["calibration"] == 5
    assert data["cohort_counts"]["test"] == 10
    assert "Exploratory research prediction" in data["disclaimer"]


def test_lightweight_profile_blocks_xgboost_target_inference(monkeypatch):
    monkeypatch.setenv("AMR_DEPLOYMENT_PROFILE", "lightweight")
    response = client.post(
        "/api/v1/phase6/ic50/CHEMBL372",
        json={
            "smiles": "CC(=O)OC1=CC=CC=C1C(=O)O",
            "assay_id": "CHEMBL764816",
            "model": "xgboost",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "MODEL_UNAVAILABLE"


def test_lightweight_profile_disables_pooled_ic50_conformal(monkeypatch):
    monkeypatch.setenv("AMR_DEPLOYMENT_PROFILE", "lightweight")
    response = client.post(
        "/api/v1/phase6/conformal/ic50",
        json={"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "unavailable"
    assert "no finite 90% or 95% target-specific intervals are available" in response.json()["reason"]
