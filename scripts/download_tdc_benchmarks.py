#!/usr/bin/env python3
"""Download selected public Therapeutics Data Commons benchmark datasets.

Examples:
  python scripts/download_tdc_benchmarks.py --datasets AMES hERG DILI --out data/raw/tdc
  python scripts/download_tdc_benchmarks.py --datasets Solubility_AqSolDB Caco2_Wang --group adme --out data/raw/tdc
  python scripts/download_tdc_benchmarks.py --datasets BindingDB_IC50 --group dti --out data/raw/tdc

Dataset availability and naming can change between PyTDC releases. This script
fails loudly and records package version / dataset retrieval date where possible.
"""
from __future__ import annotations

import argparse
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


def get_version(package: str) -> str:
    try:
        from importlib.metadata import version
        return version(package)
    except Exception:
        return "unknown"


def load_dataset(name: str, group: str):
    if group == "tox":
        from tdc.single_pred import Tox
        return Tox(name=name)
    if group == "adme":
        from tdc.single_pred import ADME
        return ADME(name=name)
    if group == "dti":
        from tdc.multi_pred import DTI
        return DTI(name=name)
    raise ValueError(f"Unsupported group: {group}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datasets", nargs="+", required=True)
    parser.add_argument("--group", choices=["tox", "adme", "dti"], default="tox")
    parser.add_argument("--out", default="data/raw/tdc")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "pytDC_version": get_version("PyTDC"),
        "group": args.group,
        "datasets": [],
    }

    failures = []
    for name in args.datasets:
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
        try:
            dataset = load_dataset(name, args.group)
            frame = dataset.get_data()
            if not isinstance(frame, pd.DataFrame):
                frame = pd.DataFrame(frame)
            if frame.empty:
                raise RuntimeError("Dataset returned no rows")
            destination = out_dir / f"{safe_name}.csv"
            frame.to_csv(destination, index=False)
            item = {
                "name": name,
                "file": str(destination),
                "rows": int(len(frame)),
                "columns": list(frame.columns),
                "sha256": None,
            }
            try:
                import hashlib
                h = hashlib.sha256(destination.read_bytes()).hexdigest()
                item["sha256"] = h
            except OSError:
                pass
            manifest["datasets"].append(item)
            print(f"Saved {name}: {len(frame):,} rows -> {destination}")
        except Exception as exc:  # report each failure and continue with remaining datasets
            failures.append({"name": name, "error": str(exc)})
            print(f"FAILED {name}: {exc}")

    manifest["failures"] = failures
    manifest_path = out_dir / "retrieval_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Manifest: {manifest_path}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
