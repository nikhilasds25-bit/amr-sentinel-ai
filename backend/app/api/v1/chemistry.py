import hashlib
import re
import time
from typing import Literal
from urllib.parse import quote

import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from rdkit import Chem, rdBase
from rdkit.Chem import AllChem, Descriptors, Lipinski, QED, rdMolDescriptors
from rdkit.Chem.Draw import rdMolDraw2D


router = APIRouter(prefix="/chemistry", tags=["chemistry"])
PUBCHEM_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "AMR-Sentinel-AI-Research-Portfolio/0.1"})


class ResolveRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4096)
    query_type: Literal["name", "pubchem_cid", "smiles", "inchi", "inchikey"] = "name"


class StructureRequest(BaseModel):
    smiles: str = Field(min_length=1, max_length=4096)
    include_3d: bool = True


class DescriptorRequest(BaseModel):
    smiles: str = Field(min_length=1, max_length=4096)
    fingerprint: dict | None = None


def pubchem_get(url: str, timeout: float = 12.0, retries: int = 3):
    last_error = None
    for attempt in range(retries):
        try:
            response = SESSION.get(url, timeout=timeout)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            last_error = exc
            if attempt < retries - 1:
                time.sleep(0.5 * (attempt + 1))
    raise HTTPException(
        status_code=502,
        detail={"code": "PUBCHEM_UNAVAILABLE", "message": f"PubChem request failed after {retries} attempts", "source_error": str(last_error)},
    )


def parse_mol(smiles: str):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SMILES", "message": "RDKit could not parse the supplied molecular input"})
    return mol


def descriptor_panel(mol):
    return {
        "molecular_formula": rdMolDescriptors.CalcMolFormula(mol),
        "molecular_weight": round(Descriptors.MolWt(mol), 4),
        "mol_logp": round(Descriptors.MolLogP(mol), 4),
        "tpsa": round(rdMolDescriptors.CalcTPSA(mol), 4),
        "hbd": Lipinski.NumHDonors(mol),
        "hba": Lipinski.NumHAcceptors(mol),
        "rotatable_bonds": Lipinski.NumRotatableBonds(mol),
        "ring_count": mol.GetRingInfo().NumRings(),
        "aromatic_ring_count": rdMolDescriptors.CalcNumAromaticRings(mol),
        "formal_charge": Chem.GetFormalCharge(mol),
        "qed": round(float(QED.qed(mol)), 4),
    }


def svg_for(mol: Chem.Mol) -> str:
    drawer = rdMolDraw2D.MolDraw2DSVG(420, 300)
    options = drawer.drawOptions()
    options.addStereoAnnotation = True
    drawer.DrawMolecule(mol)
    drawer.FinishDrawing()
    return drawer.GetDrawingText()


def morgan_fingerprint(mol):
    fp = rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048)
    on_bits = list(fp.GetOnBits())
    return {"type": "morgan", "radius": 2, "n_bits": 2048, "on_bits": on_bits, "on_bit_count": len(on_bits)}


def canonical_values(mol):
    try:
        inchi = Chem.MolToInchi(mol)
        inchikey = Chem.MolToInchiKey(mol)
    except Exception:
        inchi = None
        inchikey = None
    return {
        "canonical_smiles": Chem.MolToSmiles(mol, canonical=True, isomericSmiles=False),
        "isomeric_smiles": Chem.MolToSmiles(mol, canonical=True, isomericSmiles=True),
        "inchi": inchi,
        "inchikey": inchikey,
    }


@router.post("/resolve")
def resolve_compound(payload: ResolveRequest):
    query = payload.query.strip()
    if payload.query_type == "smiles":
        mol = parse_mol(query)
        smiles = query
        source = "RDKit"
        source_id = hashlib.sha256(query.encode()).hexdigest()[:16]
        name = "User supplied structure"
    elif payload.query_type == "inchi":
        mol = Chem.MolFromInchi(query)
        if mol is None:
            raise HTTPException(status_code=422, detail={"code": "INVALID_INCHI", "message": "RDKit could not parse the supplied InChI"})
        smiles = Chem.MolToSmiles(mol)
        source = "User/InChI"
        source_id = "inchi"
        name = "User supplied InChI"
    elif payload.query_type == "inchikey":
        encoded = quote(query, safe="")
        record = pubchem_get(f"{PUBCHEM_BASE}/compound/inchikey/{encoded}/property/CanonicalSMILES,IsomericSMILES,InChI,InChIKey,IUPACName,MolecularFormula,MolecularWeight,XLogP,TPSA,HBondDonorCount,HBondAcceptorCount,RotatableBondCount/JSON")
        if record is None:
            raise HTTPException(status_code=404, detail={"code": "PUBCHEM_RECORD_NOT_FOUND", "message": "No PubChem record matched this InChIKey"})
        props = record.json()["PropertyTable"]["Properties"][0]
        smiles = props.get("IsomericSMILES") or props.get("CanonicalSMILES") or props.get("SMILES") or props.get("ConnectivitySMILES")
        if not smiles:
            raise HTTPException(status_code=502, detail={"code": "PUBCHEM_PROPERTY_FAILURE", "message": "PubChem returned no SMILES for this compound"})
        mol = parse_mol(smiles)
        source = "PubChem PUG REST"
        source_id = props.get("InChIKey", query)
        name = props.get("IUPACName")
    else:
        namespace = "name" if payload.query_type == "name" else "cid"
        encoded = quote(query, safe="")
        cid_response = pubchem_get(f"{PUBCHEM_BASE}/compound/{namespace}/{encoded}/cids/JSON")
        if cid_response is None:
            raise HTTPException(status_code=404, detail={"code": "PUBCHEM_RECORD_NOT_FOUND", "message": "No PubChem compound matched this query"})
        cids = cid_response.json().get("IdentifierList", {}).get("CID", [])
        if not cids:
            raise HTTPException(status_code=404, detail={"code": "PUBCHEM_RECORD_NOT_FOUND", "message": "PubChem returned no compound identifier"})
        cid = int(cids[0])
        properties = "MolecularFormula,MolecularWeight,SMILES,ConnectivitySMILES,InChI,InChIKey,XLogP,TPSA,HBondDonorCount,HBondAcceptorCount,RotatableBondCount,IUPACName"
        prop_response = pubchem_get(f"{PUBCHEM_BASE}/compound/cid/{cid}/property/{properties}/JSON")
        if prop_response is None:
            raise HTTPException(status_code=502, detail={"code": "PUBCHEM_PROPERTY_FAILURE", "message": "PubChem returned an identifier but properties could not be retrieved"})
        props = prop_response.json()["PropertyTable"]["Properties"][0]
        smiles = props.get("IsomericSMILES") or props.get("CanonicalSMILES") or props.get("SMILES") or props.get("ConnectivitySMILES")
        if not smiles:
            raise HTTPException(status_code=502, detail={"code": "PUBCHEM_PROPERTY_FAILURE", "message": "PubChem returned no SMILES for this compound"})
        mol = parse_mol(smiles)
        source = "PubChem PUG REST"
        source_id = str(cid)
        name = props.get("IUPACName")

    canonical = canonical_values(mol)
    return {
        "compound_id": hashlib.sha256(canonical["isomeric_smiles"].encode()).hexdigest()[:16],
        "source": source,
        "source_id": source_id,
        "name": name,
        "input_smiles": query if payload.query_type in {"smiles", "inchi"} else smiles,
        "properties": descriptor_panel(mol),
        "warnings": [],
        "rdkit_version": rdBase.rdkitVersion,
        "standardisation_profile": "RDKit_MolFromSmiles_v1",
        "fingerprint": morgan_fingerprint(mol),
        **canonical,
        "image_svg": svg_for(mol),
    }


@router.post("/structure")
def structure(payload: StructureRequest):
    mol = parse_mol(payload.smiles)
    canonical = canonical_values(mol)
    conformer_status = "not_requested"
    conformer_sdf = None
    warnings = []
    if payload.include_3d:
        conformer_status = "generated"
        conformer_mol = Chem.Mol(mol)
        conformer_mol = Chem.AddHs(conformer_mol)
        try:
            params = AllChem.ETKDGv3()
            params.randomSeed = 0xF00D
            result = AllChem.EmbedMolecule(conformer_mol, params)
            if result == -1:
                raise RuntimeError("RDKit conformer embedding failed")
            try:
                AllChem.MMFFOptimizeMolecule(conformer_mol, maxIters=300)
            except Exception as exc:
                warnings.append(f"MMFF optimisation was unavailable: {exc}")
            conformer_sdf = Chem.MolToMolBlock(conformer_mol)
        except Exception as exc:
            conformer_status = "failed"
            warnings.append(f"3D conformer generation failed: {exc}")
    return {
        "valid": True,
        "image_svg": svg_for(mol),
        "conformer_status": conformer_status,
        "conformer_sdf": conformer_sdf,
        "warnings": warnings,
        **canonical,
    }


@router.post("/descriptors")
def descriptors(payload: DescriptorRequest):
    mol = parse_mol(payload.smiles)
    return {
        "canonical_smiles": canonical_values(mol)["canonical_smiles"],
        "isomeric_smiles": canonical_values(mol)["isomeric_smiles"],
        "properties": descriptor_panel(mol),
        "fingerprint": morgan_fingerprint(mol),
        "rdkit_version": rdBase.rdkitVersion,
        "standardisation_profile": "RDKit_MolFromSmiles_v1",
    }
