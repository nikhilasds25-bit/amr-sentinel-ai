# AMR Sentinel AI — Deployment Guide

## Recommended zero-cost portfolio deployment

- Frontend: Vercel (static Vite app).
- Backend: Render Free Python web service.
- Deployment profile: `lightweight`.

The public lightweight profile exposes:
- PubChem compound resolution and RDKit 2D/3D structure processing.
- Ames Random Forest prediction.
- Molecular similarity and applicability-domain workflows.
- Target-specific protein-target IC50 Random Forest inference for listed cohorts.
- Research reports and endpoint status.

The public lightweight profile intentionally does not expose:
- GCN/GAT inference (PyTorch/PyG is not installed in the low-memory service).
- XGBoost inference.
- ChemBERTa inference.
- Pooled heterogeneous protein-target IC50 prediction.
- Generic pooled IC50 conformal intervals (the historical pooled artifact is retained for audit only).
- SHAP unless the optional `requirements-explainability.txt` is installed.

Target-specific IC50 predictions are exploratory research outputs from small cohorts. They are not externally validated, do not have target-specific conformal intervals because current calibration cohorts are too small, and must not be used for clinical, prescribing or experimental go/no-go decisions.

## 1. Push this project to GitHub

Create a new GitHub repository named `AMR_Sentinel_AI`, extract the deployment package, and push the complete project root. Do not upload `.env` files or credentials.

## 2. Deploy the backend on Render

1. Sign in to Render and choose **New → Web Service**.
2. Connect the GitHub repository.
3. Keep the repository root as the Root Directory.
4. Use the settings in `render.yaml`:
   - Runtime: Python
   - Build command: `pip install --no-cache-dir -r requirements-api.txt`
   - Start command: `python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port $PORT`
   - Health check: `/health`
5. Keep `AMR_DEPLOYMENT_PROFILE=lightweight`.
6. Deploy and verify:
   - `https://YOUR-SERVICE.onrender.com/health`
   - `https://YOUR-SERVICE.onrender.com/docs`

If your Vercel hostname differs from `https://amr-sentinel-ai.vercel.app`, update Render's `CORS_ORIGINS` environment variable to the exact frontend origin and redeploy.

## 3. Deploy the frontend on Vercel

1. Import the same GitHub repository in Vercel.
2. Keep the project Root Directory at the repository root.
3. Use the checked-in `vercel.json` build and output configuration.
4. Add these Project Environment Variables for Production (and Preview if desired):
   - `VITE_API_BASE_URL=https://YOUR-SERVICE.onrender.com`
   - `VITE_AMR_PROFILE=lightweight`
5. Deploy or redeploy after adding/changing environment variables.

`VITE_API_BASE_URL` is a public browser setting, not a secret. It must contain the Render API origin without `/api/v1`.

## 4. Smoke test the deployed application

1. Open the Vercel website.
2. Search for `aspirin` in Chemical Lab.
3. Confirm compound name, PubChem provenance, 2D structure and RDKit descriptors.
4. Switch to 3D conformer and check the generated conformer.
5. Open Molecular Predictions and run the Ames Random Forest prediction using the example SMILES.
6. Open Research Validation and select a target/assay cohort. The cohort selector includes both target and assay IDs to avoid ambiguous repeated targets.
7. Confirm the IC50 result shows sample counts and an exploratory research disclaimer.
8. Confirm unavailable features are labelled honestly.

## 5. Optional capabilities

For a local full research environment, use the advanced ML and explainability requirements appropriate to the machine.

For an optional SHAP-enabled server, install `requirements-explainability.txt` only after checking the service's memory usage. Do not install PyTorch, PyTorch Geometric or Transformers on Render Free unless you move to an appropriately sized instance and validate memory use.

## Render Free-tier caveats

Render's Free web services have 512 MB RAM and 0.1 CPU, spin down after 15 minutes without inbound traffic, and can take about a minute to spin up after an idle period. The local filesystem is ephemeral. This is suitable for a portfolio/demo service, not a production healthcare or clinical service.

The application is stateless in the current configuration: trained artifacts and curated data are shipped with the deployment. Do not add user uploads or persistent research records without a proper persistent storage design.

## Scientific scope

This is a computational research and educational application. It is not a medical device, diagnostic system, prescribing tool, safety certification or clinical decision-support system.
