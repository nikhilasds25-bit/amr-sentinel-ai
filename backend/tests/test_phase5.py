import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


ROOT = Path(__file__).resolve().parents[2]
client = TestClient(app)


def test_phase5_similarity_invalid_smiles():
    response = client.post("/api/v1/phase5/similarity", json={"smiles": "not a smiles", "limit": 5})
    assert response.status_code == 422


def test_phase5_similarity_and_applicability():
    payload = {"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O", "task": "AMES_MUTAGENICITY_CLASSIFICATION", "limit": 5}
    similarity = client.post("/api/v1/phase5/similarity", json=payload)
    assert similarity.status_code == 200
    assert isinstance(similarity.json()["neighbors"], list)

    domain = client.post("/api/v1/phase5/applicability-domain", json=payload)
    assert domain.status_code == 200
    assert domain.json()["status"] in {"in_domain", "borderline", "out_of_domain", "invalid", "unavailable"}


def test_phase5_target_external_and_chemberta_status():
    cohorts = client.get("/api/v1/phase5/target-cohorts")
    assert cohorts.status_code == 200
    assert isinstance(cohorts.json()["cohorts"], list)

    external = client.get("/api/v1/phase5/external-validation")
    assert external.status_code == 200
    assert external.json()["status"] == "blocked"

    chemberta = client.get("/api/v1/phase5/chemberta")
    assert chemberta.status_code == 200
    assert "checkpoint" in chemberta.json()


def test_phase5_shap_local_validation():
    response = client.post(
        "/api/v1/phase5/shap/local",
        json={"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O", "task": "AMES_MUTAGENICITY_CLASSIFICATION"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in {"attached", "unavailable"}
    if data["status"] == "attached":
        assert data["numerical_validation"]["finite"] is True
        assert data["numerical_validation"]["additivity"] is True


def test_phase5_eligibility_and_chemberta_artifacts_exist():
    import pandas as pd
    cohorts = pd.read_csv(ROOT / "reports/phase5/TARGET_SPECIFIC_COHORTS.csv")
    assert (cohorts["eligible"] == True).sum() >= 1

    report_path = ROOT / "models/phase5/CHEMBERTA_PHASE5_REPORT.json"
    assert report_path.exists()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["ames"]["embedding_dimension"] == 384
    assert report["ic50"]["embedding_dimension"] == 384
