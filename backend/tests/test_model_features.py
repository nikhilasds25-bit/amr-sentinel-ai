import sys
from pathlib import Path

import joblib


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml"))

from feature_pipeline import ic50_features, morgan_features


def test_morgan_feature_dimension_matches_registry_schema():
    vector = morgan_features("CC(=O)OC1=CC=CC=C1C(=O)O")
    assert vector is not None
    assert vector.shape == (2048,)


def test_ic50_feature_dimension_matches_registry_schema():
    vector = ic50_features("CC(=O)OC1=CC=CC=C1C(=O)O")
    assert vector is not None
    assert vector.shape == (2058,)


def test_registered_model_artifacts_load():
    assert joblib.load(ROOT / "models" / "ames_random_forest_scaffold.joblib") is not None
    assert joblib.load(ROOT / "models" / "protein_target_ic50_random_forest_scaffold.joblib") is not None
