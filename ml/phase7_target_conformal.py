#!/usr/bin/env python3
"""Build target/assay-specific split-conformal interval reports.

This script deliberately reuses the exact scaffold split written during
Phase 6 model training. It does not create a second, potentially mismatched
partition for the calibration data.
"""
from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ml"))
from feature_pipeline import ic50_features  # noqa: E402
from conformal_utils import finite_sample_conformal_quantile  # noqa: E402

COVERAGES = (0.90, 0.95)
PHASE6_SPLITS = ROOT / "models/phase6/target_specific"
MODEL_DIR = ROOT / "models/phase6/target_specific"
OUT = ROOT / "models/phase7/conformal"
REPORT_DIR = ROOT / "reports/phase7"


def safe_component(value: object) -> str:
    return "".join(ch if str(ch).isalnum() or ch in "_-" else "_" for ch in str(value))[:80]


def scaffold_overlap(split: pd.DataFrame) -> list[tuple[str, str]]:
    partitions = ("train", "validation", "calibration", "test")
    overlaps: list[tuple[str, str]] = []
    sets = {
        name: set(split.loc[split["partition"].eq(name), "scaffold"].fillna("").astype(str))
        for name in partitions
    }
    for i, left in enumerate(partitions):
        for right in partitions[i + 1 :]:
            if sets[left] & sets[right]:
                overlaps.append((left, right))
    return overlaps


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    archive_dir = OUT / "archive_invalid_small_calibration"
    target_report_path = ROOT / "reports/phase6/IC50_TARGET_MODEL_REPORT.csv"
    target_report = pd.read_csv(target_report_path)

    rows: list[dict[str, object]] = []
    archived_artifacts: list[str] = [
        str(path.relative_to(ROOT)).replace("\\", "/")
        for path in archive_dir.glob("*_INVALIDATED_small_calibration.json")
    ] if archive_dir.exists() else []

    for row in target_report.itertuples(index=False):
        target_id = str(row.target_id)
        assay_id = str(row.assay_id)
        cohort_name = f"{safe_component(target_id)}_{safe_component(assay_id)}"
        split_path = PHASE6_SPLITS / f"{cohort_name}_split.csv"
        model_path = MODEL_DIR / f"{cohort_name}_random_forest.joblib"
        artifact_path = OUT / f"{cohort_name}_conformal.json"

        base: dict[str, object] = {
            "target_id": target_id,
            "assay_id": assay_id,
            "status": "INSUFFICIENT_DATA",
            "calibration_count": 0,
            "test_count": 0,
            "required_calibration_90": 9,
            "required_calibration_95": 19,
            "coverage_90_status": "INSUFFICIENT_CALIBRATION",
            "coverage_95_status": "INSUFFICIENT_CALIBRATION",
            "reason": None,
            "split_source": str(split_path.relative_to(ROOT)).replace("\\", "/"),
        }

        if not split_path.exists():
            base["reason"] = "The exact Phase 6 training split artifact is missing; no replacement split was generated."
            rows.append(base)
            continue

        split = pd.read_csv(split_path)
        required_columns = {"canonical_smiles", "scaffold", "partition", "p_value", "target_id", "assay_id"}
        missing = sorted(required_columns - set(split.columns))
        if missing:
            base["reason"] = f"Phase 6 split is missing required columns: {', '.join(missing)}."
            rows.append(base)
            continue

        # Validate that this is the same target/assay cohort used for training.
        if set(split["target_id"].astype(str)) != {target_id} or set(split["assay_id"].astype(str)) != {assay_id}:
            base["status"] = "INVALID_SPLIT"
            base["reason"] = "The saved Phase 6 split contains unexpected target or assay identifiers."
            rows.append(base)
            continue

        split["canonical_smiles"] = split["canonical_smiles"].astype(str)
        split["scaffold"] = split["scaffold"].fillna("").astype(str)
        split["partition"] = split["partition"].astype(str)
        if split["canonical_smiles"].duplicated().any():
            base["status"] = "INVALID_SPLIT"
            base["reason"] = "Duplicate canonical compounds were found in the saved Phase 6 split."
            rows.append(base)
            continue

        allowed_partitions = {"train", "validation", "calibration", "test"}
        if not set(split["partition"]).issubset(allowed_partitions):
            base["status"] = "INVALID_SPLIT"
            base["reason"] = "The saved Phase 6 split contains an unknown partition label."
            rows.append(base)
            continue

        overlaps = scaffold_overlap(split)
        if overlaps:
            base["status"] = "INVALID_SPLIT"
            base["reason"] = f"Scaffold leakage found between partitions: {overlaps}."
            rows.append(base)
            continue

        counts = split["partition"].value_counts().to_dict()
        train_count = int(counts.get("train", 0))
        validation_count = int(counts.get("validation", 0))
        calibration_count = int(counts.get("calibration", 0))
        test_count = int(counts.get("test", 0))
        base.update({
            "compound_count": int(len(split)),
            "scaffold_count": int(split["scaffold"].nunique()),
            "train_count": train_count,
            "validation_count": validation_count,
            "calibration_count": calibration_count,
            "test_count": test_count,
        })

        # Confirm counts match the split manifest used in the Phase 6 model report.
        for field, actual in (
            ("train_count", train_count),
            ("validation_count", validation_count),
            ("calibration_count", calibration_count),
            ("test_count", test_count),
        ):
            expected = getattr(row, field, None)
            if expected is not None and not pd.isna(expected) and int(expected) != actual:
                base["status"] = "INVALID_SPLIT"
                base["reason"] = f"Saved Phase 6 split {field}={actual} does not match model report {int(expected)}."
                rows.append(base)
                break
        else:
            if calibration_count == 0:
                base["reason"] = "The Phase 6 training split has no calibration observations."
                rows.append(base)
                continue
            if calibration_count < 9:
                base["status"] = "INSUFFICIENT_CALIBRATION"
                base["reason"] = (
                    f"This cohort has {calibration_count} calibration observations. "
                    "A finite 90% split-conformal interval requires at least 9 observations; "
                    "a finite 95% interval requires at least 19."
                )
                if artifact_path.exists():
                    archive_dir.mkdir(parents=True, exist_ok=True)
                    destination = archive_dir / f"{cohort_name}_INVALIDATED_small_calibration.json"
                    if not destination.exists():
                        shutil.move(str(artifact_path), str(destination))
                        archived_artifacts.append(str(destination.relative_to(ROOT)).replace("\\", "/"))
                    else:
                        artifact_path.unlink()
                rows.append(base)
                continue
            if test_count == 0:
                base["status"] = "INSUFFICIENT_TEST_DATA"
                base["reason"] = "The Phase 6 training split has no held-out test observations."
                rows.append(base)
                continue
            if not model_path.exists():
                base["status"] = "MODEL_UNAVAILABLE"
                base["reason"] = "No target-specific Random Forest artifact exists for this cohort."
                rows.append(base)
                continue

            # This RF was trained on Phase 6 train+validation records. Calibration
            # and test observations are the held-out partitions in the same split.
            model = joblib.load(model_path)
            cal_frame = split.loc[split["partition"].eq("calibration")].copy()
            test_frame = split.loc[split["partition"].eq("test")].copy()
            cal_features = [ic50_features(s) for s in cal_frame["canonical_smiles"]]
            test_features = [ic50_features(s) for s in test_frame["canonical_smiles"]]
            if any(x is None for x in cal_features + test_features):
                base["status"] = "INVALID_FEATURES"
                base["reason"] = "At least one calibration/test molecule could not be processed by the training feature pipeline."
                rows.append(base)
                continue

            X_cal = np.vstack(cal_features)
            X_test = np.vstack(test_features)
            y_cal = cal_frame["p_value"].to_numpy(dtype=float)
            y_test = test_frame["p_value"].to_numpy(dtype=float)
            cal_predictions = np.asarray(model.predict(X_cal), dtype=float)
            test_predictions = np.asarray(model.predict(X_test), dtype=float)
            residuals = np.abs(y_cal - cal_predictions)
            level_results: dict[str, object] = {}
            available_levels = 0

            for coverage in COVERAGES:
                key = f"{coverage:.2f}"
                quantile_result = finite_sample_conformal_quantile(residuals, coverage)
                if not quantile_result["available"]:
                    level_results[key] = quantile_result
                    base[f"coverage_{int(coverage * 100)}_status"] = "INSUFFICIENT_CALIBRATION"
                    base[f"required_calibration_{int(coverage * 100)}"] = quantile_result["required_calibration_count"]
                    continue

                q = float(quantile_result["quantile"])
                lower = test_predictions - q
                upper = test_predictions + q
                covered = (y_test >= lower) & (y_test <= upper)
                level_results[key] = {
                    **quantile_result,
                    "empirical_coverage": float(np.mean(covered)),
                    "mean_width": float(np.mean(upper - lower)),
                    "median_width": float(np.median(upper - lower)),
                    "test_count": int(len(y_test)),
                    "test_evaluation_note": "Empirical coverage is descriptive only; small test cohorts and scaffold shift limit interpretation.",
                }
                available_levels += 1
                base[f"coverage_{int(coverage * 100)}_status"] = "available"
                base[f"coverage_{int(coverage * 100)}"] = float(np.mean(covered))
                base[f"mean_width_{int(coverage * 100)}"] = float(np.mean(upper - lower))
                base[f"median_width_{int(coverage * 100)}"] = float(np.median(upper - lower))

            if available_levels == len(COVERAGES):
                base["status"] = "available"
            elif available_levels:
                base["status"] = "PARTIAL"
            else:
                base["status"] = "INSUFFICIENT_CALIBRATION"
            base["reason"] = (
                None if base["status"] == "available" else
                "Finite-sample order-statistic thresholds were not met for every nominal level. "
                "A finite 90% interval requires at least 9 calibration observations and a finite "
                "95% interval requires at least 19."
            )

            if available_levels:
                artifact = {
                    "method": "split_conformal_absolute_residual",
                    "target_id": target_id,
                    "assay_id": assay_id,
                    "model_artifact": str(model_path.relative_to(ROOT)).replace("\\", "/"),
                    "split_artifact": str(split_path.relative_to(ROOT)).replace("\\", "/"),
                    "split_role": "Exact Phase 6 scaffold split; model fit used train+validation; calibration/test are held out.",
                    "levels": level_results,
                    "limitations": [
                        "Finite-sample order-statistic quantiles are used; no interpolated empirical quantile.",
                        "Scaffold-based partitioning can induce distribution shift, so classical exchangeability guarantees may not apply.",
                        "Empirical test coverage is descriptive and may be unstable for small test cohorts.",
                    ],
                }
                artifact_path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
            elif artifact_path.exists():
                archive_dir.mkdir(parents=True, exist_ok=True)
                destination = archive_dir / f"{cohort_name}_INVALIDATED_small_calibration.json"
                shutil.move(str(artifact_path), str(destination))
                archived_artifacts.append(str(destination.relative_to(ROOT)).replace("\\", "/"))

            rows.append(base)

    report = pd.DataFrame(rows)
    report.to_csv(REPORT_DIR / "TARGET_CONFORMAL_REPORT.csv", index=False)
    metadata = {
        "method": "split_conformal_absolute_residual",
        "split_source": "Exact saved Phase 6 target/organism/assay scaffold split; no new split generated.",
        "finite_sample_order_statistic": "k = ceil((n_cal + 1) * nominal_coverage), 1-indexed; no interpolated quantiles.",
        "minimum_calibration_observations": {
            "90_percent": 9,
            "95_percent": 19,
        },
        "available_cohorts": int(report["status"].eq("available").sum()),
        "partial_cohorts": int(report["status"].eq("PARTIAL").sum()),
        "insufficient_calibration_cohorts": int(report["status"].eq("INSUFFICIENT_CALIBRATION").sum()),
        "invalid_split_cohorts": int(report["status"].eq("INVALID_SPLIT").sum()),
        "archived_invalidated_artifacts": archived_artifacts,
        "interpretation": "Intervals are research estimates. Scaffold grouping and small cohorts can violate exchangeability; empirical test coverage is descriptive, not a clinical or distribution-shift guarantee.",
    }
    (OUT / "TARGET_CONFORMAL_METADATA.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
