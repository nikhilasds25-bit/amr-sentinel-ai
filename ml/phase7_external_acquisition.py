#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as npd
import pandas as pd
import requests
from rdkit import Chem
from rdkit.Chem import inchi
from rdkit.Chem.Scaffolds import MurckoScaffold


BASE = "https://www.ebi.ac.uk/chembl/api/data"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "AMR-Sentinel-AI-Phase7/0.1"})


def get_json(url, retries=4):
    last = None
    for attempt in range(retries):
        try:
            response = SESSION.get(url, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            last = exc
            if attempt < retries - 1:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"ChEMBL request failed: {last}")


def molar(value, unit):
    factor = {"nM": 1e-9, "uM": 1e-6, "M": 1.0, "mM": 1e-3, "pM": 1e-12}
    if value is None or value <= 0:
        return None
    return value * factor.get(str(unit).strip().lower(), factor.get(str(unit).strip(), 0) if str(unit).strip() in factor else 0)


def canonical(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    return Chem.MolToSmiles(mol, canonical=True, isomericSmiles=False) if mol else None


def inchikey(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    try:
        return Chem.MolToInchiKey(mol)
    except Exception:
        return None


def scaffold(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    if mol is None:
        return None
    return MurckoScaffold.MurckoScaffoldSmiles(mol=mol)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offset", type=int, default=5000)
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument("--out", default="reports/phase7")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    training = pd.read_csv("data/processed/chembl_ic50.csv")
    training_canonical = set(training["smiles"].dropna().map(canonical).dropna())
    training_inchikey = set(training["smiles"].dropna().map(inchikey).dropna())
    training_scaffold = set(training["smiles"].dropna().map(scaffold).dropna())
    training_ids = set(training["source_record_id"].astype(str))
    training_compound_ids = set(training["compound_id"].astype(str))

    records = []
    offset = args.offset
    while len(records) < args.limit:
        url = f"{BASE}/activity.json?standard_type__iexact=IC50&limit=1000&offset={offset}"
        payload = get_json(url)
        activities = payload.get("activities", [])
        if not activities:
            break
        for row in activities:
            relation = row.get("standard_relation")
            unit = row.get("standard_units")
            value = row.get("standard_value")
            smiles = row.get("canonical_smiles")
            canon = canonical(smiles)
            molar_value = molar(float(value), unit) if value is not None and unit is not None else None
            if relation != "=" or canon is None or molar_value is None or molar_value <= 0:
                continue
            records.append({
                "activity_id": str(row.get("activity_id")),
                "compound_id": row.get("molecule_chembl_id"),
                "smiles": smiles,
                "canonical_smiles": canon,
                "inchikey": inchikey(smiles),
                "scaffold": scaffold(smiles),
                "target_id": row.get("target_chembl_id"),
                "target_name": row.get("target_pref_name"),
                "organism": row.get("target_organism"),
                "assay_id": row.get("assay_chembl_id"),
                "assay_type": row.get("assay_type"),
                "assay_description": row.get("assay_description"),
                "relation": relation,
                "value": float(value),
                "unit": unit,
                "p_value": -math.log10(molar_value),
                "source": "ChEMBL",
            })
            if len(records) >= args.limit:
                break
        offset += 1000
        if len(activities) < 1000:
            break

    frame = pd.DataFrame(records).drop_duplicates(subset=["activity_id"])
    if not frame.empty:
        frame["previous_seen_compound"] = frame["canonical_smiles"].isin(training_canonical)
        frame["previous_seen_inchikey"] = frame["inchikey"].isin(training_inchikey)
        frame["previous_seen_compound_id"] = frame["compound_id"].astype(str).isin(training_compound_ids)
        frame["previous_seen_scaffold"] = frame["scaffold"].isin(training_scaffold)
        frame["previous_seen_activity_id"] = frame["activity_id"].isin(training_ids)
        frame["classification"] = "previously_seen_compound"
        frame.loc[
            ~(frame["previous_seen_compound"] | frame["previous_seen_inchikey"] | frame["previous_seen_compound_id"]),
            "classification",
        ] = "novel_compound"
        frame.loc[
            frame["classification"].eq("novel_compound") & ~frame["previous_seen_scaffold"],
            "classification",
        ] = "novel_compound_unseen_scaffold"

        external_path = out / "PHASE7_EXTERNAL_IC50_CANDIDATES.csv"
        frame.to_csv(external_path, index=False)
    else:
        external_path = out / "PHASE7_EXTERNAL_IC50_CANDIDATES.csv"
        pd.DataFrame(columns=["activity_id"]).to_csv(external_path, index=False)

    report = {
        "status": "acquired_independent_candidate" if not frame.empty else "blocked",
        "source": "ChEMBL REST independent later offset",
        "source_url": BASE,
        "requested_offset": args.offset,
        "requested_limit": args.limit,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "candidate_exact_records": int(len(frame)),
        "unique_canonical_smiles": int(frame["canonical_smiles"].nunique()) if not frame.empty else 0,
        "previous_seen_compounds": int(frame["previous_seen_compound"].sum()) if not frame.empty else 0,
        "previous_seen_inchikey": int(frame["previous_seen_inchikey"].sum()) if not frame.empty else 0,
        "previous_seen_compound_ids": int(frame["previous_seen_compound_id"].sum()) if not frame.empty else 0,
        "previous_seen_scaffolds": int(frame["previous_seen_scaffold"].sum()) if not frame.empty else 0,
        "novel_unseen_scaffold_records": int(frame["classification"].eq("novel_compound_unseen_scaffold").sum()) if not frame.empty else 0,
        "external_metrics": {},
        "limitation": "Independent status requires verification that this offset is a separate source snapshot and compatible target/assay populations. Canonical and scaffold overlap are recorded but no metrics are reported until target/assay filtering is complete.",
    }
    (out / "EXTERNAL_VALIDATION_REPORT.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
