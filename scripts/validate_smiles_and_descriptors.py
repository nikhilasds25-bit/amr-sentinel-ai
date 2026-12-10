#!/usr/bin/env python3
"""Validate a CSV of SMILES and generate a starter RDKit descriptor table.

The input CSV must contain a `smiles` or `SMILES` column.
Example:
  python scripts/validate_smiles_and_descriptors.py --input data/raw/compounds.csv --out data/processed/compound_descriptors.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors, Lipinski, rdMolDescriptors, QED, AllChem


def calculate(smiles: str) -> dict:
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return {"valid_smiles": False, "error": "RDKit could not parse SMILES"}
    canonical = Chem.MolToSmiles(mol, canonical=True, isomericSmiles=True)
    result = {
        "valid_smiles": True,
        "error": None,
        "canonical_smiles": canonical,
        "molecular_formula": rdMolDescriptors.CalcMolFormula(mol),
        "molecular_weight": Descriptors.MolWt(mol),
        "mol_logp": Descriptors.MolLogP(mol),
        "tpsa": rdMolDescriptors.CalcTPSA(mol),
        "hbd": Lipinski.NumHDonors(mol),
        "hba": Lipinski.NumHAcceptors(mol),
        "rotatable_bonds": Lipinski.NumRotatableBonds(mol),
        "ring_count": rdMolDescriptors.CalcRingCount(mol),
        "aromatic_ring_count": rdMolDescriptors.CalcNumAromaticRings(mol),
        "formal_charge": Chem.GetFormalCharge(mol),
        "qed": QED.qed(mol),
        "rdkit_version": rdBase.rdkitVersion,
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    source = Path(args.input)
    if not source.exists():
        raise SystemExit(f"Input file not found: {source}")
    df = pd.read_csv(source)
    col = "smiles" if "smiles" in df.columns else "SMILES" if "SMILES" in df.columns else None
    if col is None:
        raise SystemExit("Input CSV must include a 'smiles' or 'SMILES' column")

    rows = []
    for index, smiles in enumerate(df[col].fillna("")):
        item = {"source_row": index, "input_smiles": smiles}
        item.update(calculate(smiles))
        rows.append(item)
    result = pd.DataFrame(rows)
    destination = Path(args.out)
    destination.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(destination, index=False)
    print(f"Rows: {len(result)} | valid: {int(result['valid_smiles'].sum())} | invalid: {int((~result['valid_smiles']).sum())}")
    print(f"Saved: {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
