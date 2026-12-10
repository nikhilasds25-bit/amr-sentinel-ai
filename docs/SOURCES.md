# Sources and verification notes

Sources below were checked on **10 December 2026** for this blueprint. Dataset releases, URLs, terms and vacancy pages can change; re-check before each retrieval or application.

## Drug-discovery / compound resources

1. ChEMBL downloads and current release: https://chembl.gitbook.io/chembl-interface-documentation/downloads — page lists ChEMBL 37 (May 2026) as current in the checked view.
2. PubChem PUG REST: https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest — supports compound lookups and SDF / JSON / CSV retrieval.
3. PubChem BioAssays: https://pubchem.ncbi.nlm.nih.gov/docs/bioassays — documents BioAssay data tables, dose-response, tested compounds and bulk download access.
4. Therapeutics Data Commons (TDC): https://tdcommons.ai/ — curated drug-discovery tasks and benchmark datasets.
5. TDC ADMET overview: https://tdcommons.ai/benchmark/admet_group/overview/ — lists 22 ADMET datasets and scaffold-split benchmark workflow.
6. TDC single-instance task index: https://tdcommons.ai/single_pred_tasks/overview/ — lists ADME and toxicity datasets including AMES, hERG, DILI and LD50_Zhu.
7. TDC AMES benchmark: https://tdcommons.ai/benchmark/admet_group/21ames/ — reports 7,255 samples and scaffold split.
8. TDC DILI benchmark: https://tdcommons.ai/benchmark/admet_group/22dili/ — reports 475 samples and scaffold split.
9. TDC DTI / BindingDB: https://tdcommons.ai/multi_pred_tasks/dti/ — distinguishes Kd, IC50 and Ki, documents cold-drug / cold-protein splits and reports BindingDB dataset statistics.
10. AntiMicrobial-KG overview: https://amr-accelerator.eu/antimicrobial-kg/ — describes an experimentally validated antibacterial MIC data resource and open models / downloads.
11. AntiMicrobial-KG portal: https://antimicrobial-kg.serve.scilifelab.se/
12. AntiMicrobial-KG website repository: https://github.com/IMI-COMBINE/amr-kg-website
13. BindingDB downloads: https://www.bindingdb.org/bind/BindingDBDownload.jsp
14. Explainable antimicrobial GNN dataset (Zenodo v3, CC BY-SA 4.0): https://zenodo.org/records/18445864 — includes a pathogen-specific antimicrobial activity / attribution package. The README is available at the record page.
15. Explainable antimicrobial model repository: https://github.com/MujeebOnawole/Antimicrobial_XAI_Fragment_Analysis
16. ChEMBL antimicrobial extraction workflow (GPL-3.0 repository): https://github.com/ersilia-os/chembl-antimicrobial-tasks
17. RCSB PDB download services: https://rcsb.org/docs/programmatic-access/file-download-services
18. RCSB PDB APIs: https://www.rcsb.org/docs/programmatic-access/web-apis-overview

## AMR and microbiology resources

16. NCBI Pathogen Detection: https://www.ncbi.nlm.nih.gov/pathogens/
17. NCBI AST Browser documentation: https://trace.ncbi.nlm.nih.gov/pathogens/docs/ast/ — describes submitted AST data, CSV / TSV export and measurement-sign field.
18. NCBI Isolates Browser GCP / BigQuery documentation: https://www.ncbi.nlm.nih.gov/pathogens/docs/isolates_gcp/ — states the data is available in BigQuery and that the service is alpha.
19. NCBI AMRFinderPlus: https://www.ncbi.nlm.nih.gov/pathogens/antimicrobial-resistance/AMRFinder/ — describes gene and point-mutation detection.
20. NCBI AMRFinderPlus source and licence: https://github.com/ncbi/amr — repository describes the public-domain notice for the NCBI software/database.
21. BV-BRC data documentation: https://www.bv-brc.org/webpage/system_documentation/data.html — describes genome metadata and AMR phenotype / evidence data.
22. EUCAST breakpoint tables: https://www.eucast.org/bacteria/clinical-breakpoints-and-interpretation/clinical-breakpoint-tables/ — version 16.1 was listed as valid 24 June–31 December 2026 in the checked page.
23. CARD download / terms: https://card.mcmaster.ca/download — download page states commercial-use restriction for CARD materials, with ontology exception under CC BY 4.0.

## Industry context

24. Peptris: https://peptris.com/ and https://www.peptris.com/careers.html
25. Prescience Insilico careers: https://www.prescienceinsilico.com/careers/
26. Prescience current openings: https://www.prescienceinsilico.com/careers/openings/
27. SilicoScientia: https://silicoscientia.com/ and https://silicoscientia.com/careers
28. Aganitha: https://aganitha.ai/ and https://www.aganitha.ai/careers/
29. C-CAMP: https://www.ccamp.res.in/ and https://www.ccamp.res.in/careers

## Interpretation notes

- TDC benchmark pages have dataset-specific descriptions / sizes / splits. Verify current package versions and per-dataset licences at download time.
- A source page may show data available for download without granting unrestricted redistribution. Keep data outside the public repository unless terms allow distribution.
- NCBI AST Browser data are submitter-provided phenotypic measurements and not uniformly quality-controlled by NCBI; use data quality checks.
- CARD terms are explicitly restrictive for commercial organisations. Use NCBI AMRFinderPlus as the default AMR reference pipeline for a commercial-facing portfolio demo unless CARD permission is secured.
- The full ChEMBL / BindingDB / PDB / NCBI datasets are not included in this package.
