#!/usr/bin/env python3
"""Resolve a compound through PubChem PUG REST and save metadata / structure.

Example:
  python scripts/pubchem_compound_lookup.py --query aspirin --type name --out data/raw/pubchem
  python scripts/pubchem_compound_lookup.py --query 'CC(=O)OC1=CC=CC=C1C(=O)O' --type smiles --out data/raw/pubchem
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path
from urllib.parse import quote

import requests

BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "AMR-Sentinel-AI-Research-Portfolio/0.1 (contact: project-maintainer)"})


def get_json(url: str, timeout: int = 25, retries: int = 3):
    last_error = None
    for attempt in range(retries):
        try:
            response = SESSION.get(url, timeout=timeout)
            if response.status_code == 404:
                raise LookupError("No PubChem record found for this query")
            response.raise_for_status()
            return response.json()
        except LookupError:
            raise
        except Exception as exc:
            last_error = exc
            if attempt < retries - 1:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"PubChem request failed after {retries} attempts: {last_error}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True)
    parser.add_argument("--type", choices=["name", "smiles", "cid", "inchikey"], default="name")
    parser.add_argument("--out", default="data/raw/pubchem")
    parser.add_argument("--include-sdf", action="store_true")
    args = parser.parse_args()

    namespace = {"name": "name", "smiles": "smiles", "cid": "cid", "inchikey": "inchikey"}[args.type]
    encoded = quote(args.query, safe="")
    cid_url = f"{BASE}/compound/{namespace}/{encoded}/cids/JSON"
    cid_payload = get_json(cid_url)
    cids = cid_payload.get("IdentifierList", {}).get("CID", [])
    if not cids:
        raise SystemExit("PubChem returned no CID for the supplied query")
    cid = int(cids[0])

    properties = [
        "MolecularFormula", "MolecularWeight", "CanonicalSMILES", "IsomericSMILES",
        "InChI", "InChIKey", "XLogP", "TPSA", "HBondDonorCount",
        "HBondAcceptorCount", "RotatableBondCount", "IUPACName"
    ]
    prop_url = f"{BASE}/compound/cid/{cid}/property/{','.join(properties)}/JSON"
    prop_payload = get_json(prop_url)
    record = prop_payload.get("PropertyTable", {}).get("Properties", [{}])[0]

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", str(record.get("IUPACName", f"CID_{cid}")))[:50]
    json_path = out_dir / f"{cid}_{slug}.json"
    json_path.write_text(json.dumps({"query": args.query, "query_type": args.type, "cid": cid, "properties": record, "source": "PubChem PUG REST"}, indent=2), encoding="utf-8")

    if args.include_sdf:
        sdf_url = f"{BASE}/compound/cid/{cid}/SDF?record_type=2d"
        response = SESSION.get(sdf_url, timeout=40)
        response.raise_for_status()
        (out_dir / f"{cid}.sdf").write_text(response.text, encoding="utf-8")

    print(json.dumps({"cid": cid, "saved": str(json_path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
