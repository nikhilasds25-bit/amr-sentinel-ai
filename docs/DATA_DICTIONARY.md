# Data dictionary and canonical schemas

Use canonical schemas inside the project. Preserve source-native fields in raw data and map them into canonical fields only in an explicit transformation step.

## 1. Compound table (`compound`)

| Field | Type | Meaning |
|---|---|---|
| compound_id | string | Internal stable identifier |
| source | string | PubChem, ChEMBL, BindingDB, AntiMicrobial-KG, etc. |
| source_id | string | CID, ChEMBL ID, BindingDB ID, or source key |
| name | string/null | Compound name |
| input_smiles | string | User/source input SMILES preserved as received |
| canonical_smiles | string | RDKit-canonicalised SMILES |
| isomeric_smiles | string/null | Stereochemistry-preserving SMILES |
| inchi | string/null | InChI, if available |
| inchikey | string/null | InChIKey, if available |
| molecular_formula | string/null | Formula |
| molecular_weight | float/null | g/mol |
| clogp | float/null | Record implementation |
| tpsa | float/null | Å² |
| hbd | integer/null | Hydrogen-bond donor count |
| hba | integer/null | Hydrogen-bond acceptor count |
| rotatable_bonds | integer/null | Rotatable bond count |
| formal_charge | integer/null | Net formal charge |
| rdkit_version | string | Version used for descriptors |
| standardisation_profile | string | Versioned standardisation recipe |
| created_at | datetime | UTC timestamp |

## 2. Bioactivity measurement table (`bioactivity_measurement`)

| Field | Type | Meaning |
|---|---|---|
| measurement_id | string | Stable row identifier |
| compound_id | string | Link to compound |
| organism | string/null | Species / cell line / target organism |
| strain | string/null | Strain / isolate if reported |
| target_id | string/null | Protein / gene target identifier |
| assay_id | string/null | Original assay identifier |
| endpoint | enum/string | MIC, IC50, Ki, Kd, EC50, etc. |
| relation | enum | `=`, `<`, `<=`, `>`, `>=` |
| value | float | Original numeric value |
| unit | string | Original unit |
| value_nM | float/null | Converted molar value only when conversion is valid |
| p_value | float/null | e.g. pIC50 or pMIC only for valid molar values and defined endpoint |
| assay_type | string/null | Biochemical, cell-based, microbiology, etc. |
| assay_method | string/null | Method if reported |
| source | string | Source database |
| source_record_id | string | Original record ID |
| publication_doi | string/null | DOI if reported |
| quality_flag | string | Curated quality / exclusion status |
| retrieval_date | date | Retrieval date |

**Do not transform inequality-censored measurements (`<`, `>`, etc.) into exact values without an explicit censoring strategy.** Store original value and relation. Do not assume mass concentration can be converted to molar concentration without a reliable molecular weight and matched salt/form.

## 3. AST isolate table (`isolate`)

| Field | Type | Meaning |
|---|---|---|
| isolate_id | string | Stable source accession / internal ID |
| organism | string | Organism name |
| strain | string/null | Strain name |
| assembly_accession | string/null | NCBI assembly accession |
| biosample_accession | string/null | BioSample accession |
| collection_date | date/null | Collection date |
| country | string/null | Reported country |
| host | string/null | Reported host |
| source | string | NCBI, BV-BRC, etc. |
| source_record_id | string | Original ID |

## 4. AST measurement table (`ast_measurement`)

| Field | Type | Meaning |
|---|---|---|
| ast_id | string | Stable AST row identifier |
| isolate_id | string | Link to isolate |
| antibiotic | string | Drug / test agent name |
| mic_value | float/null | MIC numeric component |
| mic_unit | string/null | Preserve original unit |
| measurement_relation | enum/null | `=`, `<`, `<=`, `>`, `>=` |
| disk_zone_mm | float/null | Disk diffusion zone if present |
| phenotype | enum/null | S / I / R or source-native label |
| testing_method | string/null | Method |
| breakpoint_authority | string/null | EUCAST / CLSI / source label |
| breakpoint_version | string/null | Exact version and date |
| lab_or_study | string/null | Provenance |
| source_record_id | string | Original record ID |
| quality_flag | string | Curator assessment |

Do not erase the difference between source-submitted S/I/R and a phenotype derived later using a selected breakpoint table.

## 5. Resistance gene evidence table (`amr_gene_evidence`)

Fields: `evidence_id`, `isolate_id`, `gene_symbol`, `allele`, `mutation`, `drug_class`, `mechanism`, `method`, `database_name`, `database_version`, `identity`, `coverage`, `evidence_grade`, `source_record_id`.

AMRFinderPlus calls are tool/database-dependent evidence. Retain tool version and database version. Do not label a gene as phenotypic resistance without evidence appropriate to the species, allele, antibiotic and mechanism.

## 6. Prediction table (`prediction`)

Fields: `prediction_id`, `compound_id` nullable, `isolate_id` nullable, `task_id`, `model_id`, `model_version`, `prediction_value`, `prediction_unit`, `class_probabilities` JSON nullable, `uncertainty_value` nullable, `applicability_domain_status`, `explanation_uri` nullable, `input_hash`, `created_at`, `disclaimer_code`.

Always return `measured` vs `predicted` provenance. A prediction must reference an immutable model version.

## 7. Required task identifiers

Use stable identifiers such as:

- `AMES_MUTAGENICITY_CLASSIFICATION`
- `HERG_LIABILITY_CLASSIFICATION`
- `DILI_CLASSIFICATION`
- `ADME_SOLUBILITY_REGRESSION`
- `ADME_CACO2_REGRESSION`
- `ANTIBACTERIAL_MIC_REGRESSION`
- `ANTIBACTERIAL_ACTIVITY_CLASSIFICATION`
- `PROTEIN_TARGET_IC50_REGRESSION`
- `AMR_AST_PHENOTYPE_CLASSIFICATION`
- `AMR_GENE_EVIDENCE_DETECTION`
- `BIOFILM_ACTIVITY_CLASSIFICATION` (future)
- `ANTIBIOTIC_SYNERGY_PREDICTION` (future)

Avoid a generic `IC50_PREDICTION` identifier; include the assay / target context.
