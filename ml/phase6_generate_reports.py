from pathlib import Path
import json
import pandas as pd


root = Path(".")
out = root / "reports/phase6"
out.mkdir(parents=True, exist_ok=True)

target_report = pd.read_csv(out.parent / "phase6/IC50_TARGET_MODEL_REPORT.csv")
target_report.to_csv(out / "PHASE6_MODEL_COMPARISON.csv", index=False)

cal = json.loads((root / "models/phase6/AMES_PHASE6_CALIBRATION.json").read_text(encoding="utf-8"))
conformal = json.loads((root / "models/phase6/IC50_PHASE6_CONFORMAL.json").read_text(encoding="utf-8"))
gnn = json.loads((root / "models/phase6/graph_explanations/ames_gcn_gnnexplainer.json").read_text(encoding="utf-8"))

(out / "CALIBRATION_REPORT.md").write_text(f"""# Phase 6 Ames Calibration Report

Calibration was fitted only on the 839-row Ames validation partition. The 780-row test partition was untouched
until final test evaluation.

## Random Forest

- Raw Brier: {cal['models']['random_forest']['raw']['brier_score']:.6f}
- Raw log loss: {cal['models']['random_forest']['raw']['log_loss']:.6f}
- Raw ECE: {cal['models']['random_forest']['raw']['ece']:.6f}
- Platt Brier: {cal['models']['random_forest']['platt']['brier_score']:.6f}
- Platt log loss: {cal['models']['random_forest']['platt']['log_loss']:.6f}
- Isotonic Brier: {cal['models']['random_forest']['isotonic']['brier_score']:.6f}

## XGBoost

- Raw Brier: {cal['models']['xgboost']['raw']['brier_score']:.6f}
- Raw log loss: {cal['models']['xgboost']['raw']['log_loss']:.6f}
- Raw ECE: {cal['models']['xgboost']['raw']['ece']:.6f}
- Platt Brier: {cal['models']['xgboost']['platt']['brier_score']:.6f}
- Platt log loss: {cal['models']['xgboost']['platt']['log_loss']:.6f}
- Isotonic Brier: {cal['models']['xgboost']['isotonic']['brier_score']:.6f}

GCN, GAT and frozen ChemBERTa calibration is pending a calibration-transform implementation with validation-only fitting.
Raw probabilities are not described as scientifically calibrated where these validations are absent.
""", encoding="utf-8")

(out / "CONFORMAL_VALIDATION.md").write_text(f"""# Phase 6 Conformal Validation

Pooled exploratory protein-target IC50 conformal intervals use scaffold-isolated 65/10/10/15 partitions.

- Train: {conformal['partitions']['train']}
- Validation: {conformal['partitions']['validation']}
- Calibration: {conformal['partitions']['calibration']}
- Test: {conformal['partitions']['test']}
- Calibration residual count: {conformal['calibration_quantile_count']}

90% empirical coverage: {conformal['coverage']['0.9']['coverage']:.6f}
90% mean interval width: {conformal['coverage']['0.9']['mean_interval_width']:.6f}
95% empirical coverage: {conformal['coverage']['0.95']['coverage']:.6f}
95% mean interval width: {conformal['coverage']['0.95']['mean_interval_width']:.6f}

Final test MAE: {conformal['mae']:.6f}
Final test RMSE: {conformal['rmse']:.6f}
Final test R2: {conformal['r2']:.6f}

Coverage is not guaranteed under scaffold or assay distribution shift. Intervals apply only to the heterogeneous
pooled exploratory protein-target pIC50 model and are not antibacterial MIC or IC50 intervals.
""", encoding="utf-8")

(out / "APPLICABILITY_DOMAIN_REPORT.md").write_text("""# Phase 6 Applicability Domain Report

The Phase 6 reliability endpoint derives the nearest-training Morgan/Tanimoto similarity and thresholds from the
training-partition distribution: 5th percentile for OUT_OF_DOMAIN and 25th percentile for BORDERLINE.

The status is returned as IN_DOMAIN, BORDERLINE or OUT_OF_DOMAIN. Target-specific predictions additionally report
INSUFFICIENT_DATA or MODEL_UNAVAILABLE when no validated cohort or artifact exists.
""", encoding="utf-8")

(out / "GNNEXPLAINER_VALIDATION.md").write_text(f"""# Phase 6 GNNExplainer Validation

Status: {gnn.get('status')}

Attempted method: PyTorch Geometric GNNExplainer on the Ames GCN checkpoint.

Exact blocker:
`{gnn.get('reason', 'No reason recorded')}`

No graph atom/bond attribution is presented as validated. Node masks, edge masks and perturbation tests are not
reported as successful unless the installed runtime can produce finite, stable explanations.
""", encoding="utf-8")

(out / "TARGET_COHORT_TRAINING_REPORT.md").write_text(f"""# Phase 6 Target-Cohort Training Report

Assay-compatible cohorts were filtered by target ID, organism, assay ID and assay type.
The initial minimum is 30 unique compounds and 10 distinct scaffolds with 65/10/10/15 partition isolation.

Successful eligible cohorts: {len(target_report)}

{target_report[['target_id','target_name','organism','assay_id','compounds','scaffolds','train_count','validation_count','calibration_count','test_count','status']].to_markdown(index=False)}

Every cohort contains RF, XGBoost, GCN and GAT artifacts where the target script completed.
Small test partitions and unstable correlations should not be interpreted as strong external generalization.
""", encoding="utf-8")

(out / "PHASE6_COMPLETION_REPORT.md").write_text(f"""# Phase 6 Completion Report

## Actual work completed

- Audited assay-compatible protein-target cohorts.
- Trained {len(target_report)} eligible target-specific assay cohorts.
- Trained RF, XGBoost, GCN and GAT for every completed eligible cohort.
- Implemented Ames validation-only calibration for RF and XGBoost.
- Implemented pooled pIC50 scaffold split-conformal intervals.
- Added target, calibration, conformal, GNN explanation, external, reliability and model-comparison API routes.
- Added a Phase 6 React research validation workspace.
- Attempted GNNExplainer and recorded the exact runtime blocker.
- Reported external validation as blocked.

## Hardware

- Python 3.13.7
- PyTorch 2.13.0+cpu
- CUDA unavailable
- CPU fallback used

## Actual conformal test counts

- Train: {conformal['partitions']['train']}
- Validation: {conformal['partitions']['validation']}
- Calibration: {conformal['partitions']['calibration']}
- Test: {conformal['partitions']['test']}
- 90% coverage: {conformal['coverage']['0.9']['coverage']:.6f}
- 95% coverage: {conformal['coverage']['0.95']['coverage']:.6f}

## Remaining limitations

- GNNExplainer perturbation validation failed due to runtime incompatibility.
- External Ames and protein-target IC50 validation remains blocked.
- GCN/GAT/ChemBERTa calibration remains pending.
- Target-specific conformal intervals remain pending.
- Target-specific predictions are not antibacterial MIC or growth-inhibition IC50.
""", encoding="utf-8")
