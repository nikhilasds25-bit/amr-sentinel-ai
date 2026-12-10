#!/usr/bin/env python3
"""Create a basic CSV data-quality audit (no model training).

Example:
  python scripts/audit_dataset.py --input data/raw/tdc/AMES.csv --out reports/ames_audit.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--smiles-column", default="Drug")
    parser.add_argument("--label-column", default="Y")
    args = parser.parse_args()

    src = Path(args.input)
    if not src.exists():
        raise SystemExit(f"File not found: {src}")
    df = pd.read_csv(src)
    payload = {
        "input_file": str(src),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "rows": int(len(df)),
        "columns": list(df.columns),
        "missing_by_column": {str(k): int(v) for k, v in df.isna().sum().items()},
        "duplicate_rows": int(df.duplicated().sum()),
        "sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
    }
    if args.smiles_column in df.columns:
        payload["unique_smiles"] = int(df[args.smiles_column].nunique(dropna=True))
        payload["missing_smiles"] = int(df[args.smiles_column].isna().sum())
    if args.label_column in df.columns:
        payload["label_distribution"] = {str(k): int(v) for k, v in df[args.label_column].value_counts(dropna=False).items()}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    print(f"Saved audit: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
