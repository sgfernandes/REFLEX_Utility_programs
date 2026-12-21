"""Build the merged Rates and Programs Database and its explorer data.

  1. Classify FEMP Utility Program Navigator DR + time-variable pricing entries by customer class (femp_classify.py).
  2. Merge industrial LBNL programs (from data/industrial_programs.csv, so run `make data` first) and FEMP programs into the
     Rates and Programs Database base workbook, removing residential and duplicates (merge_rates_programs.py).
     The merged workbook has a 'Merge Notes' sheet listing every skipped duplicate and removed program.
  3. Write data/rates_programs.csv and docs/data/rates_programs.json for the 632-entry explorer.

Run from the repository root:  python3 -E pipeline/build_rates_programs.py
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
SHEET = "Industrial Rates and Programs"


def p(rel: str) -> Path:
    path = Path(rel).expanduser()
    return path if path.is_absolute() else (ROOT / path).resolve()


ABBR = {"Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO",
        "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC", "Florida": "FL", "Georgia": "GA", "Hawaii": "HI",
        "Idaho": "ID", "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
        "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS",
        "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ",
        "New Mexico": "NM", "New York": "NY", "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK",
        "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD",
        "Tennessee": "TN", "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA", "Washington": "WA",
        "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY", "Puerto Rico": "PR"}
REGION = {st: reg for reg, sts in CFG["regions"].items() for st in sts}
# Program/Rate Type components -> explorer categories
CATEGORY = [("Time-of-Use", r"time-of-use"), ("Critical Peak Pricing", r"critical peak"), ("Dynamic / market pricing", r"dynamic|market pricing"),
            ("Interruptible / curtailable", r"interruptible|curtailable"), ("Standby service", r"standby"),
            ("Cogeneration / SPP", r"cogeneration|spp"), ("Other", r"other")]
FIELDS = {  # json key -> workbook column (stripped)
    "utility": "Utility", "name": "Program/Rate Name", "link": "Link", "description": "Description", "entry_type": "Type",
    "eia_id": "EIA Utility Number", "utility_type": "Utility Type", "program_rate_type": "Program/Rate Type",
    "dispatchable": "Dispatchable/Non Dispatchable", "enrollment": "Enrollment Type",
    "min_demand": "Minimum Demand Requirement", "max_demand": "Maximum Demand Requirement", "demand_unit": "Demand Requirement Unit",
    "availability": "Availability of Service/Applicability", "incentive_type": "Incentive Type", "dynamic_pricing_type": "Dynamic Pricing Type",
    "incentive": "Incentive $", "event_period": "Event Period", "min_curtailable": "Minimum Curtailable Load Requirement",
    "notice": "Curtailment Notice", "max_hours": "Maximum Annual Curtailable Hours", "penalty": "Penalty Clause",
    "curtailment_info": "Additional Curtailment Information", "tou_periods": "Time of Use Periods",
    "contract_term": "Minimum Contract Term", "contract_unit": "Minimum Contract Term Unit", "contract_notes": "Minimum Contract Term Notes",
    "data_source": "Data Source", "eligibility_screen": "Eligibility Screen (merge)", "duplicate_check": "Duplicate Check (merge)",
}


def run(*args) -> None:
    print("+", " ".join(str(a) for a in args))
    subprocess.run([sys.executable, "-E", *map(str, args)], check=True, cwd=ROOT)


def clean(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, float) and v == int(v):
        v = int(v)
    v = str(v).strip()
    return None if v in ("", "nan", "NA", "-", "N/A") else v


def main() -> None:
    inp, out = CFG["inputs"], CFG["outputs"]
    eia_zip = p(CFG["eia861"]["cache_dir"]) / "f8612024.zip"
    if not eia_zip.exists():
        sys.exit(f"{eia_zip} not found: run `make eia` first")
    if not p(out["programs_csv"]).exists():
        sys.exit(f"{out['programs_csv']} not found: run `make data` first")
    run("pipeline/femp_classify.py", p(inp["femp_navigator"]), p(out["femp_classified"]))
    run("pipeline/merge_rates_programs.py", p(inp["rates_programs_base"]), p(out["programs_csv"]), p(out["femp_classified"]),
        eia_zip, p(out["rates_programs_xlsx"]))

    df = pd.read_excel(p(out["rates_programs_xlsx"]), sheet_name=SHEET)
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(subset=["Utility", "Program/Rate Name"], how="all")
    records = []
    for i, r in enumerate(df.itertuples(index=False), start=2):
        row = dict(zip(df.columns, r))
        states = [s.strip() for s in str(row["State"]).split(";") if s.strip()]
        abbr = [ABBR.get(s, s) for s in states]
        ptype = str(row.get("Program/Rate Type") or "")
        src = str(row.get("Data Source") or "")
        rec = {"row": i, "states": abbr, "state_label": "; ".join(states),
               "regions": sorted({REGION[a] for a in abbr if a in REGION}),
               "source": "LBNL" if src.startswith("LBNL") else "FEMP" if src.startswith("FEMP") else "Base",
               "categories": [c for c, rx in CATEGORY if re.search(rx, ptype, re.I)] or ["Other"]}
        for k, col in FIELDS.items():
            rec[k] = clean(row.get(col))
        records.append(rec)

    flat = pd.DataFrame([{**r, "states": ";".join(r["states"]), "regions": ";".join(r["regions"]),
                          "categories": ";".join(r["categories"])} for r in records])
    flat.to_csv(p(out["rates_programs_csv"]), index=False)
    p(out["rates_programs_json"]).write_text(json.dumps(
        {"generated": dt.date.today().isoformat(), "n": len(records), "records": records}, indent=0))
    by = flat.source.value_counts().to_dict()
    print(f"rates & programs: {len(records)} entries ({by}); wrote {out['rates_programs_csv']}, {out['rates_programs_json']}")


if __name__ == "__main__":
    main()
