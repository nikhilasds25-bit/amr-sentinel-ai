# Phase 6 Target-Cohort Training Report

Assay-compatible cohorts were filtered by target ID, organism, assay ID and assay type.
The initial minimum is 30 unique compounds and 10 distinct scaffolds with 65/10/10/15 partition isolation.

Successful eligible cohorts: 13

| target_id     | target_name                                           | organism          | assay_id     |   compounds |   scaffolds |   train_count |   validation_count |   calibration_count |   test_count | status   |
|:--------------|:------------------------------------------------------|:------------------|:-------------|------------:|------------:|--------------:|-------------------:|--------------------:|-------------:|:---------|
| CHEMBL1907607 | GABA-A receptor; anion channel                        | Rattus norvegicus | CHEMBL650180 |          43 |          13 |            26 |                 11 |                   1 |            5 | ELIGIBLE |
| CHEMBL2383    | Dihydroorotate dehydrogenase (quinone), mitochondrial | Rattus norvegicus | CHEMBL666233 |          37 |          14 |            32 |                  1 |                   1 |            3 | ELIGIBLE |
| CHEMBL280     | Collagenase 3                                         | Homo sapiens      | CHEMBL717016 |          32 |          19 |            15 |                  1 |                   2 |           14 | ELIGIBLE |
| CHEMBL283     | Stromelysin-1                                         | Homo sapiens      | CHEMBL709184 |          36 |          23 |            27 |                  2 |                   2 |            5 | ELIGIBLE |
| CHEMBL2991    | Dihydroorotate dehydrogenase (quinone), mitochondrial | Mus musculus      | CHEMBL666232 |          37 |          14 |            32 |                  1 |                   1 |            3 | ELIGIBLE |
| CHEMBL3070    | Intercellular adhesion molecule 1                     | Homo sapiens      | CHEMBL698938 |          53 |          19 |            45 |                  2 |                   1 |            5 | ELIGIBLE |
| CHEMBL321     | Matrix metalloproteinase-9                            | Homo sapiens      | CHEMBL715225 |          32 |          19 |            15 |                  1 |                   2 |           14 | ELIGIBLE |
| CHEMBL332     | Interstitial collagenase                              | Homo sapiens      | CHEMBL714547 |          32 |          19 |            15 |                  1 |                   2 |           14 | ELIGIBLE |
| CHEMBL338     | Sodium-dependent dopamine transporter                 | Rattus norvegicus | CHEMBL672120 |          50 |          22 |            41 |                  2 |                   3 |            4 | ELIGIBLE |
| CHEMBL372     | Homo sapiens                                          | Homo sapiens      | CHEMBL763979 |          46 |          29 |            28 |                  2 |                   3 |           13 | ELIGIBLE |
| CHEMBL372     | Homo sapiens                                          | Homo sapiens      | CHEMBL764816 |          42 |          14 |            18 |                  8 |                   5 |           10 | ELIGIBLE |
| CHEMBL3890    | E-selectin                                            | Homo sapiens      | CHEMBL802927 |          52 |          19 |            44 |                  2 |                   1 |            5 | ELIGIBLE |
| CHEMBL4426    | Phospholipase A2                                      | Homo sapiens      | CHEMBL760952 |          38 |          18 |            31 |                  1 |                   1 |            5 | ELIGIBLE |

Every cohort contains RF, XGBoost, GCN and GAT artifacts where the target script completed.
Small test partitions and unstable correlations should not be interpreted as strong external generalization.
