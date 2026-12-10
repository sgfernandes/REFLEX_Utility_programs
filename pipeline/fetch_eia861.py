"""Download EIA Form 861 annual files and build a utility x state x year demand response panel.

Raw zips are cached outside the repository (config: eia861.cache_dir) and only downloaded
when missing, so re-running is cheap and reproducible.  Output: data/eia861_dr_panel.csv

Run from the repository root:  python3 pipeline/fetch_eia861.py
"""
from __future__ import annotations

import io
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
E = CFG["eia861"]

METRICS = {
    "number of customers enrolled": "enrolled",
    "energy savings": "energy_mwh",
    "potential peak demand savings": "potential_mw",
    "actual peak demand savings": "actual_mw",
    "customer incentives": "incentives_k",
    "all other costs": "other_costs_k",
}
SECTORS = {"residential": "res", "commercial": "com", "industrial": "ind", "transportation": "trn", "total": "total"}


def fetch(year: int, cache: Path) -> Path:
    dest = cache / f"f861{year}.zip"
    if dest.exists() and zipfile.is_zipfile(dest):
        return dest
    for tmpl in (E["url_current"], E["url_archive"]):
        url = tmpl.format(year=year)
        req = urllib.request.Request(url, headers={"User-Agent": "research-data-pipeline/1.0"})
        try:
            data = urllib.request.urlopen(req, timeout=120).read()
        except Exception:  # noqa: BLE001 - try the archive URL next
            continue
        if zipfile.is_zipfile(io.BytesIO(data)):
            dest.write_bytes(data)
            return dest
    raise RuntimeError(f"Could not download EIA-861 {year}")


def parse(zpath: Path, year: int) -> pd.DataFrame:
    z = zipfile.ZipFile(zpath)
    name = next(n for n in z.namelist() if re.search(r"demand_response", n, re.I))
    raw = pd.read_excel(io.BytesIO(z.read(name)), sheet_name=0, header=None)
    cat = raw.iloc[1].ffill()
    sec = raw.iloc[2]
    cols = []
    for c, s in zip(cat, sec):
        s_l = str(s).strip().lower()
        metric = next((v for k, v in METRICS.items() if isinstance(c, str) and c.lower().startswith(k)), None)
        if metric and s_l in SECTORS:
            cols.append(f"{metric}_{SECTORS[s_l]}")
        else:
            cols.append(re.sub(r"\W+", "_", s_l).strip("_"))
    df = raw.iloc[3:].copy()
    df.columns = cols
    df = df.loc[:, ~pd.Index(cols).duplicated()]
    keep = ["data_year", "utility_number", "utility_name", "state"] + [c for c in df.columns if re.match(r"(%s)_" % "|".join(METRICS.values()), c)]
    df = df[[c for c in keep if c in df.columns]]
    df = df[pd.to_numeric(df.utility_number, errors="coerce").notna()]
    for c in df.columns[4:]:
        df[c] = pd.to_numeric(df[c].replace(".", None), errors="coerce")
    df["data_year"] = year
    return df


def main():
    cache = Path(E["cache_dir"]).expanduser()
    cache.mkdir(parents=True, exist_ok=True)
    frames = []
    for y in E["years"]:
        frames.append(parse(fetch(y, cache), y))
        print(f"EIA-861 {y}: {len(frames[-1])} utility-state rows")
    panel = pd.concat(frames, ignore_index=True)
    out = ROOT / CFG["outputs"]["eia_panel"]
    panel.to_csv(out, index=False)
    print(f"Wrote {out.relative_to(ROOT)} ({len(panel)} rows)")


if __name__ == "__main__":
    sys.exit(main())
