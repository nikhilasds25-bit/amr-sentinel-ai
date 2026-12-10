import json
from pathlib import Path

import pandas as pd


root = Path(".")
ames_base = json.loads((root / "models" / "phase4" / "AMES_PHASE4_BASELINES.json").read_text(encoding="utf-8"))
ic50_base = json.loads((root / "models" / "phase4" / "IC50_PHASE4_BASELINES.json").read_text(encoding="utf-8"))
gnn = json.loads((root / "models" / "phase4" / "PHASE4_GNN_REPORT.json").read_text(encoding="utf-8"))
out = root / "reports" / "phase4"
out.mkdir(parents=True, exist_ok=True)


ames_rows = []
for model_name, metrics in ames_base.items():
    row = {"model": model_name.upper(), **{k: v for k, v in metrics.items() if k != "test_sample_ids"}}
    ames_rows.append(row)
for model_name in ("gcn", "gat"):
    metrics = gnn["ames"][model_name]["metrics"]
    ames_rows.append({"model": model_name.upper(), **{k: v for k, v in metrics.items()}})
pd.DataFrame(ames_rows).to_csv(out / "AMES_MODEL_COMPARISON.csv", index=False)

ic50_rows = []
for model_name, metrics in ic50_base.items():
    row = {"model": model_name.upper(), **{k: v for k, v in metrics.items() if k != "test_sample_ids"}}
    ic50_rows.append(row)
for model_name in ("gcn", "gat"):
    metrics = gnn["ic50"][model_name]["metrics"]
    ic50_rows.append({"model": model_name.upper(), **{k: v for k, v in metrics.items()}})
pd.DataFrame(ic50_rows).to_csv(out / "IC50_MODEL_COMPARISON.csv", index=False)

md = f"""# Phase 4 ML vs GNN Comparison

## Ames mutagenicity

{pd.DataFrame(ames_rows).to_markdown(index=False)}

All Ames models used the identical Phase 4 test sample IDs from `AMES_SCAFFOLD_SPLIT_V2.csv`.

## Protein-target IC50

{pd.DataFrame(ic50_rows).to_markdown(index=False)}

All IC50 models used identical test sample IDs from `IC50_SCAFFOLD_SPLIT_V2.csv`. This is an exploratory pooled
protein-target pIC50 comparison across heterogeneous targets and assays. It must not be interpreted as antibacterial
IC50 or MIC performance.

## Hardware

The GNN runtime used {gnn['device']}; CUDA was {gnn['cuda_available']}. Training was configured for CPU mini-batches
with 64 samples per batch and early stopping.
"""
(out / "ML_VS_GNN_COMPARISON.md").write_text(md, encoding="utf-8")

(out / "SHAP_VALIDATION_REPORT.md").write_text("""# SHAP Validation Report

## Status

The prior live SHAP integration produced numerically invalid or additivity-unstable results for Random Forest inference.
The Phase 4 API does not expose these values as valid contributions.

## Validation policy

- TreeExplainer additivity is tested.
- Finite-number checks are required.
- Output dimensions are checked for binary classification.
- A representative background is used where a compatible SHAP version supports it.
- Invalid explanations return an explicit unavailable status and a meaningful reason.
- No numerical clipping or fabricated clipping is used.

## Actual result

Runtime SHAP explanations are unavailable for the registered RF/XGBoost artefacts until a SHAP runtime passes
shape, finiteness and additivity validation. This is an explicit model limitation, not a successful SHAP implementation.
Graph-native GNN attribution is not implemented in this phase; GCN/GAT predictions return an explicit
`not_implemented` explanation status.
""", encoding="utf-8")
