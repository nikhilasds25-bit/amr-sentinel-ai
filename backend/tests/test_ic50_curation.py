import sys
from pathlib import Path


ML_DIR = Path(__file__).resolve().parents[2] / "ml"
sys.path.insert(0, str(ML_DIR))

from curate_chembl_ic50 import to_molar


def test_pic50_units_are_converted_only_for_exact_supported_units():
    assert to_molar(10.0, "nM") == 1e-8
    assert to_molar(1.0, "uM") == 1e-6
    assert to_molar(1.0, "M") == 1.0
    assert to_molar(1.0, "mg/mL") is None
    assert to_molar(0.0, "nM") is None
