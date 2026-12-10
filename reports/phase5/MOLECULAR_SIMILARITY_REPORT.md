# Molecular Similarity Report

The similarity engine searches the curated ChEMBL IC50 export using 2048-bit RDKit Morgan fingerprints,
radius 2 and Tanimoto similarity. Neighbours exclude the submitted canonical SMILES and duplicate compound records.

Measured values are returned only from source records. The endpoint remains protein-target IC50 and is not
antibacterial growth-inhibition IC50 or MIC.
