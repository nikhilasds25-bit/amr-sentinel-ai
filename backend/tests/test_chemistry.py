from fastapi.testclient import TestClient
from rdkit import rdBase

from app.main import app


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_invalid_smiles():
    response = client.post("/api/v1/chemistry/resolve", json={"query": "not a smiles !!!", "query_type": "smiles"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_SMILES"


def test_valid_smiles_returns_descriptors_and_structures():
    response = client.post("/api/v1/chemistry/resolve", json={"query": "CC(=O)OC1=CC=CC=C1C(=O)O", "query_type": "smiles"})
    assert response.status_code == 200
    data = response.json()
    assert data["canonical_smiles"]
    assert data["isomeric_smiles"]
    assert data["properties"]["molecular_weight"] > 0
    assert data["fingerprint"]["n_bits"] == 2048
    assert "<svg" in data["image_svg"]
    assert data["rdkit_version"] == rdBase.rdkitVersion


def test_structure_3d_generation():
    response = client.post("/api/v1/chemistry/structure", json={"smiles": "CCO", "include_3d": True})
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
    assert data["conformer_status"] in {"generated", "failed"}
    if data["conformer_status"] == "generated":
        assert "M  END" in data["conformer_sdf"]


def test_prediction_registry_contains_only_registered_models():
    registry = client.get("/api/v1/predictions/registry")
    assert registry.status_code == 200
    assert isinstance(registry.json()["models"], list)
    assert len(registry.json()["models"]) >= 10


def test_registered_prediction_inference_and_shap_response():
    ames = client.post(
        "/api/v1/predictions/AMES_MUTAGENICITY_CLASSIFICATION",
        json={"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O", "explain": True},
    )
    assert ames.status_code == 200
    ames_data = ames.json()
    assert ames_data["provenance"] == "predicted"
    assert ames_data["prediction"]["probability"] is not None
    assert ames_data["explanation"]["method"].startswith("SHAP")

    ic50 = client.post(
        "/api/v1/predictions/PROTEIN_TARGET_IC50_REGRESSION",
        json={"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O", "explain": True},
    )
    assert ic50.status_code == 200
    ic50_data = ic50.json()
    assert ic50_data["provenance"] == "predicted"
    assert ic50_data["prediction"]["unit"] == "pIC50"
    assert ic50_data["explanation"]["method"].startswith("SHAP")
