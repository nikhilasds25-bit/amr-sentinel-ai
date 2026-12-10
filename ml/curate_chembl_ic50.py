#!/usr/bin/env python3
"""Curate a small, explicit ChEMBL protein-target IC50 subset via REST.

This script excludes antibacterial assays and inequality-censored values. It
stores source/native fields and only calculates pIC50 for exact molar values.
"""
from __future__ import annotations

import argparse
import csv
import math
import time
from pathlib import Path

import requests
from rdkit import Chem


BASE = "https://www.ebi.ac.uk/chembl/api/data"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "AMR-Sentinel-AI-Phase2/0.1"})


def get_json(url: str, retries: int = 3):
    last = None
    for attempt in range(retries):
        try:
            response = SESSION.get(url, timeout=25)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            last = exc
            if attempt < retries - 1:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"ChEMBL request failed after {retries} attempts: {last}")


def to_molar(value: float, unit: str) -> float | None:
    normalized = unit.lower().replace(" ", "")
    factors = {"nm": 1e-9, "nmol/l": 1e-9, "um": 1e-6, "mm": 1e-3, "m": 1.0, "pm": 1e-12}
    factor = factors.get(normalized)
    if factor is None or value <= 0:
        return None
    return value * factor


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-chemb-id", default=None, help="Optional ChEMBL target identifier")
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--out", default="data/processed/chembl_ic50.csv")
    args = parser.parse_args()

    records = []
    offset = 0
    while len(records) < args.limit:
        target_filter = f"target_chembl_id={args.target_chemb_id}&" if args.target_chemb_id else ""
        url = f"{BASE}/activity.json?{target_filter}standard_type__iexact=IC50&limit=1000&offset={offset}"
        payload = get_json(url)
        page = payload.get("activities", [])
        if not page:
            break
        for row in page:
            relation = row.get("standard_relation")
            value = row.get("standard_value")
            unit = row.get("standard_units")
            smiles = row.get("canonical_smiles")
            if relation not in (None, "=") or value is None or unit is None or not smiles:
                continue
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                continue
            numeric = float(value)
            molar = to_molar(numeric, unit)
            pic50 = -math.log10(molar) if molar is not None else None
            records.append({
                "compound_id": row.get("molecule_chembl_id"),
                "smiles": smiles,
                "endpoint": "PROTEIN_TARGET_IC50",
                "target_id": row.get("target_chembl_id"),
                "target_name": row.get("target_pref_name"),
                "organism": row.get("target_organism"),
                "assay_id": row.get("assay_chembl_id"),
                "assay_type": row.get("assay_type"),
                "assay_description": row.get("assay_description"),
                "relation": relation,
                "value": numeric,
                "unit": unit,
                "value_nM": numeric if str(unit).lower().replace(" ", "") == "nm" else (molar * 1e9 if molar is not None else None),
                "p_value": pic50,
                "source": "ChEMBL",
                "source_record_id": row.get("activity_id"),
                "quality_flag": "exact_relation_unit_valid" if pic50 is not None else "excluded",
            })
            if len(records) >= args.limit:
                break
        offset += 1000
        if len(records) >= args.limit:
            break
        if len(page) < 1000:
            break

    destination = Path(args.out)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fields = ["compound_id", "smiles", "endpoint", "target_id", "target_name", "organism", "assay_id", "assay_type", "assay_description", "relation", "value", "unit", "value_nM", "p_value", "source", "source_record_id", "quality_flag"]
    with destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    print(f"Saved {len(records)} protein-target exact IC50 records to {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
