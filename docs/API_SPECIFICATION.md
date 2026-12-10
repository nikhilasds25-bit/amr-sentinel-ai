# API specification (initial contract)

Base path: `/api/v1`  
Content type: JSON, except file upload endpoints.  
All endpoints should return a request ID and structured errors. No endpoint may silently return mock values.

## 1. Health

`GET /health`

Response:
```json
{
  "status": "ok",
  "service": "amr-sentinel-api",
  "version": "0.1.0"
}
```

## 2. Resolve compound

`POST /chemistry/resolve`

Request:
```json
{
  "query": "aspirin",
  "query_type": "name"
}
```

Supported `query_type`: `name`, `pubchem_cid`, `smiles`, `inchi`, `inchikey`.

Response fields: `compound_id`, `source`, `source_id`, `name`, `input_smiles`, `canonical_smiles`, `isomeric_smiles`, `inchi`, `inchikey`, `properties`, `warnings`.

## 3. Render structure

`POST /chemistry/structure`

Request:
```json
{
  "smiles": "CC(=O)OC1=CC=CC=C1C(=O)O",
  "include_3d": true
}
```

Response:
```json
{
  "valid": true,
  "canonical_smiles": "...",
  "image_svg": "<svg ...>",
  "conformer_status": "generated",
  "conformer_sdf": "...",
  "warnings": []
}
```

If the API returns SVG/SDF, validate and sanitise input; never embed untrusted SVG without safe handling. Consider returning a URL / file response rather than very large JSON strings.

## 4. Calculate descriptors

`POST /chemistry/descriptors`

Request:
```json
{"smiles":"CCO","fingerprint":{"type":"morgan","radius":2,"n_bits":2048}}
```

Response includes descriptors, fingerprint metadata and RDKit version. Do not expose a huge bit array unless required by the model API.

## 5. Run prediction

`POST /predictions/{task_id}`

Common request:
```json
{
  "smiles": "...",
  "context": {
    "organism": null,
    "target_id": null,
    "assay_context": null
  },
  "explain": true
}
```

Response:
```json
{
  "task_id": "AMES_MUTAGENICITY_CLASSIFICATION",
  "model_id": "ames-rf-scaffold-v1",
  "status": "available",
  "prediction": {"label": "...", "probability": 0.0},
  "uncertainty": {"method": "...", "value": null},
  "applicability_domain": "in_domain",
  "explanation": {"method": "SHAP", "summary": []},
  "provenance": {"dataset": "TDC.AMES", "model_version": "1.0"},
  "disclaimer": "Research screening only; not a safety determination."
}
```

If the model is not trained or registered, return HTTP 503 with `MODEL_NOT_AVAILABLE`. Never substitute a placeholder score.

## 6. AMR evidence

`POST /amr/analyse-sequence` should be implemented only after AMRFinderPlus is installed and its use is documented. It may orchestrate the external command-line tool for a submitted FASTA file. It must report tool/database versions and return gene/mutation evidence, not a guaranteed phenotype.

Measured AST data should be explored through separate search/filter endpoints. Include `measurement_relation`, units, source, method and breakpoint version.

## 7. Candidate comparison

`POST /candidates/compare`

Request: list of compound identifiers / SMILES and selected task IDs. Response: per-task results, domain flags and a comparison table. Do not combine endpoints into a single score without user-visible documented weights.

## 8. Reports

`POST /reports/screening`

Create a CSV or PDF report that contains date, compound identifiers, structure, model versions, endpoint units, predictions, uncertainty, explanations, sources and disclaimers.

## 9. General API requirements

- Pydantic request/response schemas.
- Input size limits for SMILES, FASTA and uploaded files.
- Timeouts on external PubChem / structure calls.
- Rate limiting / caching for external APIs.
- Sanitise file names and uploaded content.
- Do not store uploaded sequences indefinitely by default.
- No private secrets in source control.
