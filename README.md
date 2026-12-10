# AMR Sentinel AI
### Evidence-led computational chemistry and Bio-AI research workbench

**Live application:** https://frontend-nikhilasds25-1728.vercel.app  
**API:** https://amr-sentinel-ai.onrender.com  
**API docs:** https://amr-sentinel-ai.onrender.com/docs

AMR Sentinel is a portfolio research application that connects molecular structure inspection with two carefully scoped prediction tasks: Ames mutagenicity screening and protein-target IC50 exploration. It is designed to make the input, model, dataset provenance, evaluation evidence and limitations visible rather than presenting predictions as unquestionable answers.

> **Research use only.** This application is not a medical device, diagnostic system, prescribing tool, chemical safety certification or clinical decision-support system.

---

## What is available in the public application

| Workspace | What it does | Evidence shown |
|---|---|---|
| **Chemical Lab** | Resolves a compound by name, SMILES, PubChem CID, InChI or InChIKey; validates SMILES; generates 2D and optional 3D structures; calculates RDKit descriptors. | Source provenance, canonical/isomeric SMILES, InChIKey, RDKit version and physicochemical descriptors. |
| **Ames Screening** | Runs the deployed Phase 4 Random Forest classifier on a supplied SMILES. | Predicted class and model probability, scaffold-test metrics, nearest training compounds, applicability-domain diagnostic and atom-environment perturbation sensitivity. |
| **Protein-target IC50** | Runs a Random Forest associated with an exact ChEMBL protein target and assay. | Target/assay identifiers, predicted pIC50, cohort sample counts and held-out test metrics. |
| **Evidence & Limits** | Presents model validation, calibration and research-readiness reports. | Scaffold-test metrics, calibration comparison, external-validation status and target-specific conformal sample requirements. |

The lightweight public deployment intentionally exposes one compact Ames Random Forest model and target-specific Random Forest cohorts. It does not expose unsupported model choices as selectable controls.

## Model and evaluation evidence

### Ames mutagenicity

The public Ames endpoint uses the Phase 4 Random Forest artifact and a Morgan radius-2 fingerprint with 2,048 bits. Its reported metrics come from a scaffold-held-out test partition:

| Metric | Test result |
|---|---:|
| ROC-AUC | 0.847 |
| PR-AUC | 0.855 |
| F1 | 0.783 |
| Sensitivity | 0.783 |
| Specificity | 0.754 |

These are dataset-level benchmark metrics. They are not per-compound confidence intervals, an experimental result, or proof that a compound is safe or mutagenic.

### Protein-target IC50

Protein-target activity is modelled as pIC50 for an exact target/assay cohort curated from ChEMBL. The public application requires the target and assay to be selected together. Cohorts are small and exploratory; reported test metrics vary, and some target-specific R² values are negative. No target-specific conformal interval is currently exposed.

**Protein-target IC50 is not bacterial growth-inhibition IC50 and is not MIC.** The application does not infer antibiotic susceptibility or antimicrobial resistance phenotype.

## Reliability and explainability

- **Nearest neighbours:** Morgan fingerprints are compared with the committed training partition for the selected task. Similarity is descriptive and does not imply shared activity.
- **Applicability domain:** The nearest query-to-training similarity is compared with a leave-one-out nearest-neighbour reference distribution derived from a deterministic subset of the training partition. This is a descriptive screen, not a calibrated prediction interval.
- **Atom-environment sensitivity:** The Ames model is rerun after masking fingerprint bits associated with each atom's Morgan environments. The probability change is a model-sensitivity diagnostic. It is **not SHAP**, causal attribution, a biological mechanism or experimental evidence.
- **Calibration:** Platt and isotonic results are reported from the validation partition; the held-out test partition was not used to fit the calibration mappings. Calibration methods can worsen as well as improve metrics.
- **External validation:** No independent, compatible, unseen-scaffold external dataset has passed the overlap checks. A later ChEMBL API offset was not treated as independent evidence.
- **Conformal intervals:** The current target/assay calibration cohorts do not meet finite-sample minimums: at least 9 calibration observations for a 90% interval and 19 for a 95% interval.

## Deliberately out of scope in this release

The following are not presented as working features because validated public endpoints and evidence are not available:

- Antibacterial MIC or bacterial growth-inhibition prediction.
- AMR phenotype, antibiotic susceptibility or resistance-gene interpretation.
- ADMET or toxicology beyond the Ames benchmark endpoint.
- Clinical, prescribing or experimental go/no-go recommendations.
- Public GCN/GAT, XGBoost or ChemBERTa inference.
- GNNExplainer or SHAP atom attribution in the lightweight deployment.

These capabilities may be research directions, but are not claims of the current application.

## Architecture

~~~text
React + TypeScript + Vite
        |
        | VITE_API_BASE_URL
        v
FastAPI (Render, Docker)
        |
        +-- RDKit / PubChem compound resolution
        +-- Model registry (lightweight profile)
        +-- Ames Phase 4 Random Forest
        +-- ChEMBL target/assay Random Forest cohorts
        +-- Similarity and applicability-domain analysis
        +-- Validation and research-readiness reports
~~~

- **Frontend:** React, TypeScript, Vite, 3Dmol.js.
- **Backend:** FastAPI, RDKit, NumPy, Pandas, scikit-learn and joblib.
- **Hosting:** Vercel frontend and Render Docker API.
- **Public profile:** AMR_DEPLOYMENT_PROFILE=lightweight.

## Local development

### Backend (PowerShell)

~~~powershell
cd D:\Projects\AMR_Sentinel_AI
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-api.txt
$env:AMR_DEPLOYMENT_PROFILE = "full"
$env:CORS_ORIGINS = "http://localhost:5173"
python -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
~~~

### Frontend (second terminal)

~~~powershell
cd D:\Projects\AMR_Sentinel_AI\frontend
npm ci
$env:VITE_API_BASE_URL = "http://127.0.0.1:8000"
$env:VITE_AMR_PROFILE = "lightweight"
npm run dev
~~~

Open http://localhost:5173. The backend health endpoint is http://127.0.0.1:8000/health.

### Production environment variables

**Render API**

| Key | Value |
|---|---|
| AMR_DEPLOYMENT_PROFILE | lightweight |
| CORS_ORIGINS | Exact Vercel production origin(s), comma-separated |

**Vercel frontend**

| Key | Value |
|---|---|
| VITE_API_BASE_URL | https://amr-sentinel-ai.onrender.com |
| VITE_AMR_PROFILE | lightweight |

VITE_API_BASE_URL is a browser-visible URL, not a secret. Do not commit .env files or credentials.

## Useful API routes

| Method | Route | Purpose |
|---|---|---|
| GET | /health | Backend health |
| GET | /api/v1/predictions/registry | Publicly available model registry |
| POST | /api/v1/predictions/ames-rf | Phase 4 Ames Random Forest prediction |
| POST | /api/v1/phase5/similarity | Nearest training compounds |
| POST | /api/v1/phase5/applicability-domain | Training-similarity domain diagnostic |
| POST | /api/v1/phase5/ames-atom-sensitivity | Atom-environment fingerprint masking sensitivity |
| GET | /api/v1/phase6/targets | Available target/assay cohorts |
| POST | /api/v1/phase6/ic50/{target_id} | Target- and assay-specific RF pIC50 prediction |
| GET | /api/v1/phase7/external-validation | External-validation audit |
| GET | /api/v1/phase7/target-conformal | Target-specific conformal readiness |
| GET | /api/v1/phase7/calibration | Ames calibration report |

Interactive endpoint documentation is available at /docs on the API host.

## Known deployment constraints

- Render Free services can spin down after inactivity; the first API request after idle time may be slower.
- The lightweight service ships only the artifacts needed by the public endpoints. Advanced GNN, XGBoost and transformer inference belongs in a separately provisioned research environment.
- PubChem lookup requires external network availability.
- A generated RDKit 3D conformer is a computed geometry, not an experimental structure.
- All predictions and similarity outputs remain subject to dataset coverage, assay context and applicability-domain limitations.

## Reproducibility and project structure

- backend/ — FastAPI application and endpoint routers.
- frontend/ — React application.
- ml/ — featurisation, training and similarity/reliability utilities.
- data/splits/ — committed scaffold-split manifests and rows required by the public similarity/domain endpoints.
- models/ — model registry and versioned model artifacts.
- reports/ — validation, calibration, cohort and readiness evidence.
- scripts/ — data acquisition and training utilities.

The repository keeps training/evaluation reports separate from live inference. A model is exposed publicly only when its artifact is shipped and explicitly enabled in the deployment profile.
