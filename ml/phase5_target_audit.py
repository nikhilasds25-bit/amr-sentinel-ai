from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold


def canonical(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    return Chem.MolToSmiles(mol, canonical=True, isomericSmiles=False) if mol else None


def scaffold(smiles):
    mol = Chem.MolFromSmiles(str(smiles))
    return MurckoScaffold.MurckoScaffoldSmiles(mol=mol) if mol else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/processed/chembl_ic50.csv")
    parser.add_argument("--out", default="reports/phase5")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    frame = pd.read_csv(args.input)
    frame["canonical_smiles"] = frame["smiles"].map(canonical)
    frame["scaffold"] = frame["canonical_smiles"].map(scaffold)
    exact = frame.loc[
        frame["relation"].eq("=")
        & frame["unit"].isin(["nM", "uM", "M", "mM", "pM"])
        & frame["p_value"].notna()
        & frame["canonical_smiles"].notna()
    ].copy()

    rows = []
    eligible = []
    for (target_id, target_name, organism), cohort in exact.groupby(["target_id", "target_name", "organism"], dropna=False):
        compounds = cohort["compound_id"].nunique()
        canonical_count = cohort["canonical_smiles"].nunique()
        scaffolds = cohort["scaffold"].nunique(dropna=True)
        assay_ids = cohort["assay_id"].nunique()
        eligible_flag = compounds >= 30 and canonical_count >= 30 and scaffolds >= 10 and assay_ids >= 1
        row = {
            "target_id": target_id,
            "target_name": target_name,
            "organism": organism,
            "measurements": len(cohort),
            "compounds": compounds,
            "canonical_smiles": canonical_count,
            "scaffolds": scaffolds,
            "assays": assay_ids,
            "pIC50_mean": float(cohort["p_value"].mean()),
            "pIC50_median": float(cohort["p_value"].median()),
            "pIC50_min": float(cohort["p_value"].min()),
            "pIC50_max": float(cohort["p_value"].max()),
            "eligible": eligible_flag,
        }
        rows.append(row)
        if eligible_flag:
            eligible.append(row)

    summary = pd.DataFrame(rows).sort_values(["eligible", "compounds"], ascending=[False, False])
    summary.to_csv(out / "TARGET_SPECIFIC_COHORTS.csv", index=False)
    md = f"""# Target-Specific IC50 Report

## Eligibility rule

The minimum rule is:

- at least 30 unique compounds
- at least 30 unique canonical SMILES
- at least 10 unique Bemis-Murcko scaffolds
- exact `=` relations
- supported molar-compatible units
- retained target and assay provenance

## Result

- Exact eligible target cohorts evaluated: {len(eligible)}
- Insufficient cohorts: {len(rows) - len(eligible)}

All excluded units and measurements with relations other than `=` remain separate and were not converted or pooled.

```json
{json.dumps(eligible, indent=2)}
```

Generated: {datetime.now(timezone.utc).isoformat()}
"""
    (out / "TARGET_SPECIFIC_IC50_REPORT.md").write_text(md, encoding="utf-8")
    print(json.dumps({"eligible_targets": len(eligible), "insufficient_targets": len(rows) - len(eligible)}))


if __name__ == "__main__":
    main()
