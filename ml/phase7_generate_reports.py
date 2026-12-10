from pathlib import Path
import json
import pandas as pd


root = Path(".")
out = root / "reports/phase7"
out.mkdir(parents=True, exist_ok=True)

external = json.loads((out / "EXTERNAL_VALIDATION_REPORT.json").read_text(encoding="utf-8"))
conformal = pd.read_csv(out / "TARGET_CONFORMAL_REPORT.csv")
calibration = json.loads((root / "models/phase7/calibration/PHASE7_AMES_CALIBRATION.json").read_text(encoding="utf-8"))
gnn = json.loads((root / "models/phase6/graph_explanations/ames_gcn_gnnexplainer.json").read_text(encoding="utf-8"))

(out / "EXTERNAL_VALIDATION_REPORT.md").write_text(f"""# Phase 7 External Validation Report

Status: {external.get('status')}

- Candidate exact ChEMBL IC50 records: {external.get('candidate_exact_records', 0)}
- Unique canonical SMILES: {external.get('unique_canonical_smiles', 0)}
- Previous-seen compounds: {external.get('previous_seen_compounds', 0)}
- Previous-seen InChIKeys: {external.get('previous_seen_inchikey', 0)}
- Previous-seen compound IDs: {external.get('previous_seen_compound_ids', 0)}
- Previous-seen scaffolds: {external.get('previous_seen_scaffolds', 0)}
- Novel unseen-scaffold records: {external.get('novel_unseen_scaffold_records', 0)}

No external model metrics are reported because every acquired candidate overlaps the existing training compounds.
Ames external data remains blocked because no verified BioAssay endpoint/AID was acquired.
""", encoding="utf-8")

(out / "GNNEXPLAINER_REPORT.md").write_text(f"""# Phase 7 GNNExplainer Report

Status: {gnn.get('status')}

Dependency versions:
- NumPy 2.5.1
- PyTorch 2.13.0+cpu
- PyTorch Geometric 2.8.0.post1

Exact blocker:
`{gnn.get('reason')}`

Contiguous NumPy mask conversion was tested, but the installed PyG explanation path still attempts tensor conversion
with negative-stride arrays. Atom masks, bond masks and perturbation validation remain unavailable.
""", encoding="utf-8")

available = int(conformal["status"].eq("available").sum()) if "status" in conformal else 0
partial = int(conformal["status"].eq("PARTIAL").sum()) if "status" in conformal else 0
insufficient = int(conformal["status"].eq("INSUFFICIENT_CALIBRATION").sum()) if "status" in conformal else 0
(out / "TARGET_CONFORMAL_REPORT.md").write_text(f"""# Phase 7 Target-Specific Conformal Report

## Status

- Fully available cohorts (90% and 95% finite intervals): {available}
- Partial cohorts (90% only): {partial}
- Insufficient calibration cohorts: {insufficient}

## Finite-sample requirements

For split conformal at nominal coverage `c`, use the order statistic `k = ceil((n_cal + 1) * c)` (1-indexed).
A finite order statistic exists only when `k <= n_cal`.

- 90% interval: at least **9** calibration observations.
- 95% interval: at least **19** calibration observations.

The implementation uses the exact sorted order statistic, not an interpolated empirical quantile.
It reuses the exact Phase 6 scaffold split on which each target-specific RF model was trained (fit on train + validation; calibration and test remain held out).

## Cohort report

{conformal.to_markdown(index=False)}

No interval is published for a nominal level when its finite-sample calibration requirement is not met.
Scaffold-based splits can induce distribution shift, so the classical exchangeability guarantee may not apply; test coverage is descriptive and small test cohorts make it unstable.
""", encoding="utf-8")

rf = calibration["models"]["random_forest"]
xgb = calibration["models"]["xgboost"]
(out / "CALIBRATION_REPORT.md").write_text(f"""# Phase 7 Ames Calibration Report

Calibrators were fitted using the validation partition only. The test partition was not used for calibration.

## Random Forest

Raw: Brier {rf['raw']['brier_score']:.6f}, log loss {rf['raw']['log_loss']:.6f}, ECE {rf['raw']['ece']:.6f}
Platt: Brier {rf['platt']['brier_score']:.6f}, log loss {rf['platt']['log_loss']:.6f}, ECE {rf['platt']['ece']:.6f}
Isotonic: Brier {rf['isotonic']['brier_score']:.6f}, log loss {rf['isotonic']['log_loss']:.6f}, ECE {rf['isotonic']['ece']:.6f}

## XGBoost

Raw: Brier {xgb['raw']['brier_score']:.6f}, log loss {xgb['raw']['log_loss']:.6f}, ECE {xgb['raw']['ece']:.6f}
Platt: Brier {xgb['platt']['brier_score']:.6f}, log loss {xgb['platt']['log_loss']:.6f}, ECE {xgb['platt']['ece']:.6f}
Isotonic: Brier {xgb['isotonic']['brier_score']:.6f}, log loss {xgb['isotonic']['log_loss']:.6f}, ECE {xgb['isotonic']['ece']:.6f}

GCN, GAT and ChemBERTa calibration remains pending until validation-sampled raw probability arrays are
registered as separate, leakage-audited calibration inputs.
""", encoding="utf-8")

(out / "RESEARCH_READINESS_REPORT.md").write_text("""# Phase 7 Research Readiness Report

## Ready

- Target-specific RF/XGBoost/GCN/GAT artifact registry
- Historical pooled heterogeneous conformal artifact is retained only for audit; its generic prediction endpoint is disabled
- Validation-only Ames RF/XGBoost calibration
- Applicability-domain, nearest-compound and target provenance endpoints
- Honest external-validation and GNN-explanation unavailable states

## Not ready

- Independent Ames external validation
- Independent non-overlapping protein-target IC50 external validation
- Validated GNN atom/bond explanation
- GCN/GAT/ChemBERTa calibrated probabilities
- Target-specific conformal intervals for small calibration cohorts (finite-sample thresholds: 9 for 90%, 19 for 95%)

All computational outputs remain predictions or validation statistics, not experimental measurements or clinical results.
""", encoding="utf-8")

(out / "PHASE7_COMPLETION_REPORT.md").write_text(f"""# Phase 7 Completion Report

## External validation

Later-offset ChEMBL IC50 candidates: {external.get('candidate_exact_records', 0)}
Candidates overlapping canonical SMILES: {external.get('previous_seen_compounds', 0)}
Novel unseen-scaffold candidates: {external.get('novel_unseen_scaffold_records', 0)}
No external metrics are reported.

## GNNExplainer

GNNExplainer remains unavailable. Exact NumPy/PyG negative-stride blocker is documented.

## Target-specific conformal

Fully available cohorts: {int((conformal.status == 'available').sum()) if 'status' in conformal else 0}
Partial 90%-only cohorts: {int((conformal.status == 'PARTIAL').sum()) if 'status' in conformal else 0}
Insufficient calibration cohorts: {int((conformal.status == 'INSUFFICIENT_CALIBRATION').sum()) if 'status' in conformal else 0}
Finite-sample calibration minima: 9 observations for 90%, 19 observations for 95%.
The exact Phase 6 scaffold split is reused; no replacement calibration split is generated.

## Ames calibration

RF and XGBoost raw, Platt and isotonic results are saved under `models/phase7/calibration`.
Calibration uses validation data only; test data was not used.

## Remaining limitations

- Independent external data blocked
- GNN explanations blocked
- GCN/GAT/ChemBERTa calibration pending
- Small target cohorts lack conformal calibration samples
""", encoding="utf-8")
