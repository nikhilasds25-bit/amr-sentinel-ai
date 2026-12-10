from __future__ import annotations

import numpy as np
import torch
from rdkit import Chem
from torch_geometric.data import Data


HYBRIDIZATION = [
    Chem.rdchem.HybridizationType.S,
    Chem.rdchem.HybridizationType.SP,
    Chem.rdchem.HybridizationType.SP2,
    Chem.rdchem.HybridizationType.SP3,
    Chem.rdchem.HybridizationType.SP3D,
    Chem.rdchem.HybridizationType.SP3D2,
]


def atom_features(atom):
    try:
        ring = int(atom.IsInRing())
        chirality = int(atom.GetChiralTag())
    except Exception:
        ring = 0
        chirality = 0
    hybrid = atom.GetHybridization()
    return [
        atom.GetAtomicNum(),
        atom.GetDegree(),
        atom.GetFormalCharge(),
        HYBRIDIZATION.index(hybrid) if hybrid in HYBRIDIZATION else len(HYBRIDIZATION),
        int(atom.GetIsAromatic()),
        atom.GetTotalNumHs(),
        chirality,
        ring,
    ]


def bond_features(bond):
    bond_types = [
        Chem.rdchem.BondType.SINGLE,
        Chem.rdchem.BondType.DOUBLE,
        Chem.rdchem.BondType.TRIPLE,
        Chem.rdchem.BondType.AROMATIC,
    ]
    bond_type = bond.GetBondType()
    return [
        bond_types.index(bond_type) if bond_type in bond_types else len(bond_types),
        int(bond.GetIsConjugated()),
        int(bond.IsInRing()),
        int(bond.GetStereo()),
        int(bond.GetBondDir()),
    ]


def smiles_to_graph(smiles: str, y=None, sample_id=None):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None or mol.GetNumAtoms() == 0:
        return None
    nodes = torch.tensor([atom_features(a) for a in mol.GetAtoms()], dtype=torch.float)
    edge_index = []
    edge_attr = []
    for bond in mol.GetBonds():
        i, j = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        feat = bond_features(bond)
        edge_index.extend([[i, j], [j, i]])
        edge_attr.extend([feat, feat])
    if mol.GetNumBonds() == 0:
        edge_index = torch.empty((2, 0), dtype=torch.long)
        edge_attr = torch.empty((0, 5), dtype=torch.float)
    else:
        edge_index = torch.tensor(edge_index, dtype=torch.long).t().contiguous()
        edge_attr = torch.tensor(edge_attr, dtype=torch.float)
    data = Data(x=nodes, edge_index=edge_index, edge_attr=edge_attr)
    if y is not None:
        data.y = torch.tensor([y], dtype=torch.float)
    if sample_id is not None:
        data.sample_id = sample_id
    return data

