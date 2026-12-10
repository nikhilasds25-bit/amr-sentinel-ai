"""Shared molecular feature generation for training and prediction."""
from __future__ import annotations

import numpy as np
from rdkit import Chem
from rdkit.Chem import Descriptors, Lipinski, QED, rdMolDescriptors


MORGAN_RADIUS = 2
MORGAN_BITS = 2048
DESCRIPTOR_NAMES = [
    "MolWt", "MolLogP", "TPSA", "HBD", "HBA", "RotatableBonds",
    "RingCount", "AromaticRingCount", "FormalCharge", "QED",
]


def morgan_features(smiles: str) -> np.ndarray | None:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    return np.array(
        rdMolDescriptors.GetMorganFingerprintAsBitVect(
            mol, MORGAN_RADIUS, nBits=MORGAN_BITS
        ),
        dtype=np.uint8,
    )


def ic50_features(smiles: str) -> np.ndarray | None:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    fingerprint = list(
        rdMolDescriptors.GetMorganFingerprintAsBitVect(
            mol, MORGAN_RADIUS, nBits=MORGAN_BITS
        )
    )
    descriptors = [
        Descriptors.MolWt(mol),
        Descriptors.MolLogP(mol),
        rdMolDescriptors.CalcTPSA(mol),
        Lipinski.NumHDonors(mol),
        Lipinski.NumHAcceptors(mol),
        Lipinski.NumRotatableBonds(mol),
        mol.GetRingInfo().NumRings(),
        rdMolDescriptors.CalcNumAromaticRings(mol),
        Chem.GetFormalCharge(mol),
        float(QED.qed(mol)),
    ]
    return np.array(fingerprint + descriptors, dtype=np.float64)
