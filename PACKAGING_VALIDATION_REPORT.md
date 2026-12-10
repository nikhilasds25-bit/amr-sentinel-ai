# AMR Sentinel AI — Updated Package and Review Validation Report

## Package summary

- Package root: extracted project contents (no wrapper folder in ZIP)
- Archive entries (file entries): 282
- Model registry entries: 64
- Model checksum entries: 84
- Research report files: 43
- Runtime data files: 10
- Missing registry artifacts: 0

## Deployment corrections included

- Normalised registry artifact paths to POSIX separators and retained the cross-platform resolver with root-traversal protection.
- Added the Render lightweight profile and retained only the compact Ames RF in the general prediction registry.
- Kept optional SHAP lazy-loaded; the FastAPI app no longer imports SHAP at startup.
- Separated the lightweight API requirements from optional SHAP and advanced GNN/Transformer dependencies.
- Added the exact target+assay cohort requirement for ambiguous target-specific IC50 prediction.
- Disabled the generic pooled heterogeneous protein-target IC50 conformal endpoint.
- Removed the production frontend localhost API fallback and documented Vercel `VITE_API_BASE_URL`.
- Pinned Python 3.13 and Node 24 deployment runtimes.

## Scientific correction

The earlier Phase 7 report incorrectly treated a cohort with five calibration observations as supporting finite 90% and 95% target-specific split-conformal intervals. The corrected finite-sample rule uses the `k = ceil((n_cal + 1) * coverage)`-th sorted residual, with no interpolation:

- 90% finite interval: at least 9 calibration observations.
- 95% finite interval: at least 19 calibration observations.

The conformal workflow now reuses the exact Phase 6 target/organism/assay scaffold split associated with each model, validates split counts and scaffold disjointness, and publishes no interval for cohorts below the relevant minimum. All 13 current cohorts are marked `INSUFFICIENT_CALIBRATION`. The prior five-observation interval was archived.

The later-offset ChEMBL page contained 500 records, all overlapping previously represented compounds/scaffolds. Independent external validation remains blocked; no external metrics are claimed. GNNExplainer remains unavailable because the installed PyTorch Geometric/NumPy stack still fails the negative-stride path.

## Review-environment verification

- Backend tests excluding `backend/tests/test_phase4.py`: **30 passed**.
- `backend/tests/test_phase4.py` could not be collected in this review container because `torch_geometric` is not installed.
- Model-load tests emit scikit-learn version warnings here: the review interpreter uses 1.8 while the artifacts were built with 1.9. The Render API requirements pin scikit-learn 1.9.0.
- Frontend production build was not independently completed in this review runtime: this container has Node 22, while 3Dmol requires Node 24. The package pins Node 24 using `.nvmrc`/`.node-version` and the frontend engine declaration.
- No deployment was performed to the user's GitHub, Render or Vercel accounts; no public URL has been created.

## Automated package checks

- All 64 active registry artifact paths resolve: PASS.
- Secret-pattern scan: PASS.
- Absolute workstation path scan: PASS.

## Remaining launch steps

1. Push this package to a GitHub repository.
2. Create the Render service from `render.yaml` with `AMR_DEPLOYMENT_PROFILE=lightweight`.
3. Set `CORS_ORIGINS` to the exact deployed Vercel origin.
4. Set Vercel `VITE_API_BASE_URL` to the actual Render origin and `VITE_AMR_PROFILE=lightweight`.
5. Verify deployed health and browser workflows.

This is a computational research/portfolio demo, not a clinical diagnostic, prescribing or production healthcare system.
