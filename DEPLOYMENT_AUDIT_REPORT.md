# AMR Sentinel AI — Source and Deployment Audit

## Scope
Reviewed the uploaded `AMR_Sentinel_AI_COMPLETE.zip` (269 entries) and extracted its source, model registry, deployment manifests, backend routers, frontend and runtime dependencies.

## Blocking issues found in the uploaded package

1. **Linux-incompatible registry paths:** 62 of the 64 registry entries used Windows backslash artifact paths. On Render/Linux, `Path("models\\...")` treats backslashes as ordinary filename characters, so registered model loading would fail. A shared artifact-path resolver now normalises slash direction and rejects project-root traversal.
2. **Incomplete Render dependencies:** `requirements-api.txt` did not include scikit-learn even though joblib model artifacts require it. `phase5.py` imported SHAP at module import time even though SHAP was not in the API requirements. Runtime dependencies are now pinned to the packaged model environment; SHAP is lazy/optional.
3. **Heavy models on free tier:** the registry exposed GCN/GAT/ChemBERTa and pooled IC50 artifacts despite the Render Free instance's tight memory budget. A `lightweight` deployment profile now exposes only the compact Ames RF endpoint and target-specific RF inference. Advanced endpoints remain available in the full local profile or are reported unavailable in the public profile.
4. **Misleading pooled IC50 option:** the general pooled protein-target IC50 endpoint lacked a selected target context. It is no longer exposed by the lightweight public registry/UI; target-specific inference is the supported public workflow.
5. **Ambiguous target cohort selector:** CHEMBL372 appears with two assay cohorts. The previous UI selected by target ID alone, and the API selected the first matching row. The target selector now uses target+assay cohort identity and the API requires `assay_id` when a target maps to multiple assays.
6. **Insufficient target cohort evaluation:** target-specific IC50 responses now return the actual cohort partition counts, available test metrics and a clear exploratory/low-sample disclaimer.
7. **Frontend API fallback:** production previously fell back to `localhost:8000`, which points to the visitor's own computer. The frontend now shows a configuration warning and expects `VITE_API_BASE_URL` to be set in Vercel.

## Changes made in the patched source

- Portable model artifact path resolution.
- Lightweight model registry and endpoint gating.
- Optional/lazy SHAP import.
- Target+assay-specific selection.
- IC50 sample-count and scientific limitation fields in API responses.
- Removed pooled protein-target IC50 from lightweight prediction selector.
- Optional advanced inference dependencies separated from the Render API runtime.
- Pinned Python 3.13 minor version for Render compatibility with the packaged model environment.
- Render health check and environment variables.
- Vercel `npm ci` build, static output and environment template.
- Deployment guide and regression tests.

## Verified in this review environment

- ZIP archive integrity passed (269 entries).
- All 64 registry artifact paths resolve after cross-platform path normalisation.
- FastAPI app imports.
- Lightweight registry returns only the intended compact Ames model.
- Ames Random Forest prediction endpoint returned HTTP 200 with an actual model artifact.
- Target/assay cohort API returns 13 cohorts.
- Duplicate target CHEMBL372 now requires an assay ID.
- Target-specific RF inference returned HTTP 200 with assay provenance, partition counts and explicit research disclaimer.
- Lightweight profile rejects XGBoost target inference and disables pooled conformal IC50.
- The original full backend suite could not be run in this review environment because `torch_geometric` is not installed. The original Copilot packaging log reported 27 tests passing in its own environment.
- After the final conformal correction, backend tests excluding the GNN-specific Phase 4 test module passed in this review environment: 30 passed. The Phase 4 module could not be collected because this review environment does not have `torch_geometric`.
- Model-loading tests emitted scikit-learn version warnings because this review interpreter has scikit-learn 1.8 while the model artifacts were created with 1.9; the deployment requirements pin 1.9.0.
- Frontend `npm ci` did not complete within the review environment's 120-second limit; the local Node 22 runtime is below 3Dmol's declared Node 24 requirement. The package pins Node 24.x. A fresh frontend production build was not independently completed in this review runtime.

## Not claimed

- No deployment has been performed to the user's Render or Vercel accounts.
- No public URL has been created.
- The free Render memory limit has not been measured under production traffic.
- External validation remains unavailable.
- GNNExplainer remains unavailable.
- SHAP requires the optional dependency in this lightweight deployment.


## Additional scientific correction made during package review

- The prior target-specific conformal report incorrectly presented the CHEMBL372 / CHEMBL764816 cohort with five calibration observations as having finite 90% and 95% intervals. This review corrected the order-statistic implementation: finite 90% intervals require at least 9 calibration observations; finite 95% intervals require at least 19.
- The Phase 7 conformal pipeline now reuses the exact Phase 6 target/organism/assay scaffold split used to fit the registered target model and validates split counts and scaffold non-overlap.
- All 13 current cohorts are now `INSUFFICIENT_CALIBRATION`; the previous five-observation interval artifact was archived and is no longer active.
- The later-offset ChEMBL page has been relabelled as non-independent because all 500 records overlap previously represented compounds/scaffolds; no external metrics are claimed.
