# Data acquisition guide

Read this before downloading. The catalog is a curated acquisition plan, not a redistribution licence. Store source URLs, release dates, licence text, citations and checksums alongside each downloaded dataset.

## A. First datasets to acquire

### 1. TDC AMES — mutagenicity classification

- Source: https://tdcommons.ai/benchmark/admet_group/21ames/
- Role: binary Ames mutagenicity benchmark.
- Published TDC benchmark size shown on the page: 7,255 compounds.
- Acquisition: `python scripts/download_tdc_benchmarks.py --datasets AMES --out data/raw/tdc`
- Important: the AMES assay endpoint is not interchangeable with general carcinogenicity. Keep dataset label semantics intact.

### 2. TDC hERG — cardiotoxicity liability benchmark

- Source: https://tdcommons.ai/single_pred_tasks/tox/
- Role: hERG liability; TDC documents regression targets and a binary hERG inhibition task.
- Acquisition: use TDC `Tox(name="hERG")`.
- Important: check the returned columns / task definition and do not invent a concentration or threshold. Use the benchmark's specified labels.

### 3. TDC DILI — drug-induced liver injury

- Source: https://tdcommons.ai/benchmark/admet_group/22dili/
- TDC benchmark page reports 475 compounds.
- Acquisition: use TDC `Tox(name="DILI")`.
- Important: small dataset. Treat as a difficult benchmark; do not overstate generalisation.

### 4. TDC ADME benchmarks

- Source: https://tdcommons.ai/benchmark/admet_group/overview/
- Collection: 22 datasets across absorption, distribution, metabolism, excretion and toxicity-related benchmarks.
- Recommended initial subset: `Solubility_AqSolDB`, `Caco2_Wang`, `CYP3A4_Veith` or one alternative selected after task review.
- Acquisition: use TDC `ADME(name="Solubility_AqSolDB")` etc. Verify exact dataset names in the current TDC release.

### 5. AntiMicrobial-KG — antibacterial MIC data

- Discovery / data resource: https://amr-kg.serve.scilifelab.se/
- Background, publication and download references: https://amr-accelerator.eu/antimicrobial-kg/
- Codebase: https://github.com/IMI-COMBINE/amr-kg-website
- Role: experimentally measured in-vitro antibacterial MIC data across microbial groups.
- Acquisition: use the data / model downloads linked by the AntiMicrobial-KG portal and repository. Inspect the precise licence and dataset format before integrating.
- Important: preserve organism, strain, assay, source, units and MIC inequalities. MIC regression and MIC activity classification must be separate tasks.

### 5B. Explainable antimicrobial activity benchmark (S. aureus / E. coli / C. albicans)

- Latest record: https://zenodo.org/records/18445864 (version 3, 1 February 2026).
- Repository: https://github.com/MujeebOnawole/Antimicrobial_XAI_Fragment_Analysis
- Role: a complementary GNN / explainability benchmark for antimicrobial activity against *S. aureus*, *E. coli* and *C. albicans*.
- The Zenodo record lists a 618.7 MB archive and CC BY-SA 4.0. Its README describes pathogen-specific datasets, prediction outputs and molecular substructure attribution.
- Acquisition: download only if you have sufficient disk space; inspect the archive and README before extracting. Keep it separate from AntiMicrobial-KG and from TDC benchmarks.
- Important: the README describes an activity threshold of MIC ≤ 64 μg/mL for its labels. This is that project's operational label definition, not a universal susceptibility breakpoint. Reproduce its exact protocol if comparing to its published model. Do not interpret it as clinical S/I/R.

### 6. NCBI AST Browser — measured AMR phenotype

- Browser: https://www.ncbi.nlm.nih.gov/pathogens/ast/
- Documentation: https://trace.ncbi.nlm.nih.gov/pathogens/docs/ast/
- Role: submitted phenotypic antibiotic susceptibility test rows. The browser supports CSV / TSV export from the filtered table.
- Acquisition: filter to a manageable organism / antibiotic subset, export CSV/TSV, and save the search filters and date. For larger-scale work, investigate NCBI's BigQuery resources.
- Important: NCBI states these are user-submitted data and relationships among fields are not all verified; retain source and quality flags. MIC/disk diffusion measurements may include `>`, `<`, `>=`, `<=`, `==` in a measurement-sign column. Do not discard this sign.

### 7. NCBI Isolates Browser + AMRFinderPlus

- Pathogen Detection: https://www.ncbi.nlm.nih.gov/pathogens/
- AMRFinderPlus: https://www.ncbi.nlm.nih.gov/pathogens/antimicrobial-resistance/AMRFinder/
- Source code, licence and installation: https://github.com/ncbi/amr
- Role: genome/isolate metadata and resistance gene / mutation evidence.
- Acquisition: select isolates from the Isolates Browser; download displayed metadata and associated assemblies where available. Install AMRFinderPlus using official instructions and update its reference database with the supported updater.
- Important: NCBI describes AMRFinderPlus as identifying AMR genes and resistance-associated point mutations. This is genotypic evidence, not a replacement for measured AST.

## B. Additional / later datasets

### 8. ChEMBL

- Current release page: https://chembl.gitbook.io/chembl-interface-documentation/downloads
- ChEMBL release shown as current on 10 Dec 2026 in this research: ChEMBL 37 (May 2026).
- Web services: https://www.ebi.ac.uk/chembl/api/data/docs
- Role: measured bioactivity / assay values including IC50, MIC and related endpoints where present.
- Acquisition: use the REST API / web-resource client for selected assay records; the full database dump is substantially larger and unnecessary for an MVP.
- Curation requirements: select by assay organism, assay type, endpoint, standard relation, units, confidence / assay quality, duplicate handling and publication source. Keep IC50, MIC, Ki, Kd and EC50 as separate endpoints.
- Note: ChEMBL is heterogeneous. An IC50 value must be interpreted in its specific assay context. A generic protein-target IC50 does not mean antibacterial growth IC50.

### 9. BindingDB / TDC BindingDB_IC50

- TDC DTI documentation: https://tdcommons.ai/multi_pred_tasks/dti/
- BindingDB downloads: https://www.bindingdb.org/bind/BindingDBDownload.jsp
- Role: small molecule – protein target binding affinity. TDC documents separate Kd, IC50 and Ki datasets and recommends cold-drug / cold-protein style generalisation tests.
- Acquisition: `python scripts/download_tdc_benchmarks.py --datasets BindingDB_IC50 --out data/raw/tdc`.
- Important: this is protein-target binding IC50, not antibacterial growth inhibition IC50.

### 9B. ChEMBL antimicrobial extraction pipeline (reference workflow)

- Repository: https://github.com/ersilia-os/chembl-antimicrobial-tasks
- Role: reproducible extraction and binarisation workflow for ChEMBL antimicrobial assay data.
- Acquisition: use as a reference for assay filtering and task construction; inspect the repository licence (GPL-3.0) before copying code into a differently licensed project.
- Important: expert-defined activity thresholds are task-specific. Do not copy labels without understanding their organism / assay assumptions.

### 10. PubChem Compound / BioAssay

- PUG REST: https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest
- BioAssay docs: https://pubchem.ncbi.nlm.nih.gov/docs/bioassays
- Role: compound identifiers, isomeric SMILES, 2D/3D SDF, assay results and activity tables.
- Acquisition: use `scripts/pubchem_compound_lookup.py` for single compound lookups; use PUG REST / BioAssay downloads for selected assays.
- Important: query specific assays and inspect the depositor protocol. Do not pool unrelated bioassays into a single target.

### 11. RCSB Protein Data Bank

- Download instructions: https://rcsb.org/docs/programmatic-access/file-download-services
- API overview: https://www.rcsb.org/docs/programmatic-access/web-apis-overview
- Role: experimentally determined macromolecular structures, ligands and structure metadata.
- Acquisition: download selected PDB/mmCIF entries, not the entire archive.

### 12. BV-BRC

- Data documentation: https://www.bv-brc.org/webpage/system_documentation/data.html
- Role: microbial genome metadata, phenotype and curated AMR information.
- Acquisition: use search / workspace or documented services to obtain a selected organism and phenotype cohort.
- Important: metadata and evidence sources vary. Harmonise before joining with NCBI data.

### 13. EUCAST clinical breakpoints

- Current breakpoint tables: https://www.eucast.org/bacteria/clinical-breakpoints-and-interpretation/clinical-breakpoint-tables/
- On the specification date, version 16.1 is listed for 24 June–31 December 2026.
- Role: versioned interpretation of measured MIC / disk diffusion into S/I/R where supported.
- Acquisition: download the official XLS/PDF for the correct period and record its version in each derived label.
- Important: breakpoints are not universal across organisms, antibiotics or testing methods. Do not use a breakpoint where EUCAST says no breakpoint is available. If using CLSI, treat it as a separate authority/version.

## C. Restricted / cautionary sources

### CARD

- Download page: https://card.mcmaster.ca/download
- CARD's download page states that use or reproduction by commercial organisations is prohibited without written permission; its ontology files are an exception under CC BY 4.0.
- Because the portfolio is intended for employment with commercial Bio-AI companies, do not package CARD sequence/reference data or rely on unrestricted commercial reuse unless written permission or current terms clearly allow it. NCBI AMRFinderPlus is the safer default reference workflow for this project.

### ZINC / purchasable compound libraries

- Website: https://zinc.docking.org/
- Use only a small, filtered library for a later virtual screening demonstration. Review current terms and vendor conditions. Do not make the MVP dependent on a huge library download.

## D. Data acquisition folder convention

```text
data/
  raw/
    tdc/                 # benchmark downloads, untouched
    chembl/              # selected ChEMBL exports
    antimicrobial_kg/    # original source files
    ncbi_ast/            # original CSV/TSV exports
    ncbi_isolates/       # isolate metadata / accession lists
    pubchem/             # lookup JSON/SDF/CSV
    bindingdb/           # selected DTI data if needed
  interim/               # parsed / normalised but not final features
  processed/             # curated modelling tables; regenerate via scripts
  reference/             # permitted reference DB/tool files; keep versioned
  manifests/             # source, licence, retrieval date, checksum, filters
```

Never overwrite raw files. Save each source's retrieval date, original filename, URL, licence / usage note, SHA-256 and query/filter parameters in a manifest.
