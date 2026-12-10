# AMR Sentinel AI - Portable Package

## Contents

- `backend/`: FastAPI application, Pydantic API routes and test suite.
- `frontend/`: React, Vite and TypeScript application.
- `ml/`: Training, splitting, graph, calibration, conformal and acquisition scripts.
- `scripts/`: Data and PubChem utility scripts.
- `docs/`: Architecture, API, data dictionary and implementation specifications.
- `reports/`: Validation reports through Phase 7.
- `data/`: Curated runtime IC50 data, Phase 4 scaffold splits and Ames benchmark data.
- `models/`: Registry, trained artifacts, calibration, conformal, schemas and feature assets.

## Local setup

Backend:

```powershell
py -3.13 -m pip install -r requirements-api.txt
py -3.13 -m pip install joblib shap scikit-learn xgboost torch torch-geometric transformers
py -3.13 -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Set `VITE_API_BASE_URL=http://127.0.0.1:8000` for a local frontend or the deployed backend URL for deployment.

Set `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173` on the backend. Add the deployed frontend origin for production.

## Tests

```powershell
py -3.13 -m pytest backend/tests -q
cd frontend
npm run build
```

## API

- Health: `/health`
- Chemical: `/api/v1/chemistry/resolve`, `/structure`, `/descriptors`
- Predictions: `/api/v1/predictions/{task_id}` and model-specific aliases
- Registry: `/api/v1/predictions/registry`
- Phase 5: `/api/v1/phase5/*`
- Phase 6: `/api/v1/phase6/*`
- Phase 7: `/api/v1/phase7/*`

## Model registry

The active registry is `models/model_registry.json`. Relative artifact paths are resolved from the extracted project root.

Available scope includes Ames RF/XGBoost/GCN/GAT, pooled protein-target IC50 RF/XGBoost/GCN/GAT,
target-specific assay cohorts, frozen ChemBERTa downstream artifacts, calibration artifacts and conformal artifacts.

GNN graph-native attribution remains explicitly unavailable until the installed NumPy/PyG negative-stride issue is resolved.
No external Ames or non-overlapping IC50 validation is represented as external: it remains blocked.

## Deployment

- Docker: `Dockerfile`
- Render: `render.yaml`
- Vercel frontend: `vercel.json`
- Environment template: `.env.example`

The Docker image installs the API dependencies and includes runtime datasets and model artifacts. Configure CORS and API URL at deployment.

## Scientific limitations

The app does not provide diagnosis or prescribing advice. Ames outputs are benchmark-level research predictions.
Protein-target IC50 outputs are not antibacterial growth-inhibition IC50 or MIC measurements.
Target, assay and protein context are required for target-specific interpretation.
The historical pooled protein-target IC50 conformal artifact is retained for audit only and its generic prediction endpoint is disabled. Target-specific cohorts remain exploratory; all current cohorts have insufficient calibration observations for finite target-specific 90%/95% intervals. Conformal coverage is not guaranteed under scaffold or assay shift.
