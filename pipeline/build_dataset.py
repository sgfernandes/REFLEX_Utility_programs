"""Build the REFLEX industrial load-flexibility program dataset.

Repeatable pipeline:
  1. Load coded program records from the LBNL demand flexibility program dataset.
  2. Load the Automated C&I screening workbook: attach source URLs to coded records and
     collect programs that were screened out ("no device") plus the additional_programs
     list as *candidate* records that still need coding.
  3. De-duplicate candidates against coded records (state + fuzzy PA/program name).
  4. Seed/append pipeline/manual_coding.csv (team-maintained; existing rows are never
     overwritten) and apply any values the team has filled in as overrides.
  5. Derive standardized fields (region, notice minutes/tier, incentive components,
     normalized $/kW values, industrial relevance).
  6. Validate and write outputs + a QA report.

Run from the repository root:  python3 pipeline/build_dataset.py
"""
from __future__ import annotations

import datetime as dt
import difflib
import json
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())


def p(rel: str) -> Path:
    path = Path(rel).expanduser()
    return path if path.is_absolute() else (ROOT / path).resolve()


# Fields the team can fill in manual_coding.csv (any schema field may be overridden).
NEW_CODING_FIELDS = [
    "industrial_eligible", "min_size_kw", "participation_pathway", "penalty_type",
    "baseline_method", "contract_term_months", "program_status",
]
MANUAL_META = ["coding_status", "coder", "coded_date", "notes"]

OUTPUT_FIELDS = [
    "program_id", "state", "region", "pa_name", "prog_name", "program_type", "customer_class",
    "industrial_relevant", "record_source", "coding_status", "technology_required", "pilot",
    "has_opt_out", "has_enrollment_cap", "event_season", "event_hours_max", "event_count_max",
    "total_event_hours_max", "event_window_summer", "event_notification", "notice_minutes_min",
    "notice_tier", "grid_emergency", "grid_frequency", "rate_or_tariff_dependency",
    "incentive_type", "has_upfront", "has_capacity", "has_performance", "incentive_free_device",
    "upfront_amount", "upfront_unit", "capacity_amount", "capacity_unit", "perf_amount", "perf_unit",
    "capacity_usd_per_kw_yr", "perf_usd_per_kw_yr", "perf_usd_per_kwh",
    *NEW_CODING_FIELDS, "urls",
]


# ----------------------------------------------------------------------------- helpers
def norm(s) -> str:
    return re.sub(r"[^a-z0-9 ]", " ", str(s).lower()).strip() if isinstance(s, str) else ""


CLASS_TAG = {"Residential": "res", "Commercial and/or Industrial": "ci"}


def pid(state, pa, prog, cls, ptype) -> str:
    return slug(state, pa, prog, ptype) + "-" + CLASS_TAG.get(cls, "na")


def slug(*parts) -> str:
    return "-".join(re.sub(r"[^a-z0-9]+", "-", norm(x)).strip("-") for x in parts if isinstance(x, str))[:120]


def sim(a, b) -> float:
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def region_of(state):
    for r, states in CFG["regions"].items():
        if state in states:
            return r
    return None


WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "eight": 8, "ten": 10, "twelve": 12}


def parse_notice_minutes(text):
    """Shortest advance notice the program allows, in minutes (None if unspecified)."""
    if not isinstance(text, str) or not text.strip():
        return None
    t = text.lower()
    if "after the event" in t:
        return None
    vals = []
    if re.search(r"no (advance|advanced )?notif|no advance|without advanced notice|concurrent|when dispatch begins", t):
        vals.append(0)
    for n, _ in re.findall(r"(\d+(?:\.\d+)?)\s*(minute|min\b)", t):
        vals.append(float(n))
    for n in re.findall(r"(\d+(?:\.\d+)?|one|two|three|four|five|six|eight|ten|twelve)[ -]*(?:hour|hr)", t):
        vals.append(float(WORDNUM.get(n, n)) * 60)
    if re.search(r"day.ahead|day before|prior business day|previous day", t):
        vals.append(1440)
    return min(vals) if vals else None


def notice_tier(m):
    if m is None or pd.isna(m):
        return "Not specified"
    if m == 0:
        return "None / real-time"
    if m < 60:
        return "Under 1 hour"
    if m <= 240:
        return "1-4 hours"
    return "Day-ahead"


def first_number(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(v))
    return float(m.group().replace(",", "")) if m else None


def season_months(row):
    if row.get("event_season") == "Summer only":
        s, e = row.get("event_month_start_summer"), row.get("event_month_end_summer")
        try:
            s, e = int(float(s)), int(float(e))
            return (e - s) % 12 + 1
        except (TypeError, ValueError):
            return 4
    if row.get("event_season") == "Winter only":
        return 4
    return 12


def per_kw_annual(amount, unit, months):
    """Normalize a $/kW incentive to $/kW-yr. Returns None for non-$/kW units."""
    if amount is None or not isinstance(unit, str):
        return None
    u = unit.lower().split("\n")[0]
    if "kwh" in u or "kw" not in u:
        return None
    if "month" in u:
        return amount * months
    return amount  # per year / per season / averaged across events in a season


def per_kwh(amount, unit):
    if amount is None or not isinstance(unit, str):
        return None
    return amount if "kwh" in unit.lower().split("\n")[0] else None


# ----------------------------------------------------------------------------- loaders
def load_lbnl() -> pd.DataFrame:
    d = pd.read_excel(p(CFG["inputs"]["lbnl_programs"]), sheet_name="data")
    d = d[d.state.notna() & d.prog_name.notna()].copy()
    d["record_source"] = "LBNL EMP 2026 program dataset"
    d["coding_status"] = "coded"
    d["technology_required"] = 1
    return d


def hyperlink_rows(path: Path, sheet: str) -> list[dict]:
    """Read a sheet with openpyxl so hyperlink targets behind display text are kept."""
    ws = openpyxl.load_workbook(path)[sheet]
    rows = list(ws.iter_rows())
    header = [str(c.value).strip() if c.value is not None else "" for c in rows[0]]
    out = []
    for r in rows[1:]:
        rec, urls = {}, []
        for h, c in zip(header, r):
            target = c.hyperlink.target if c.hyperlink is not None else None
            val = c.value
            if h.lower().startswith("url") or h == "Link":
                u = target or (val if isinstance(val, str) and val.startswith("http") else None)
                if u:
                    urls.append(u.strip())
            elif h:
                rec[h] = val
        rec["_urls"] = urls
        if any(v not in (None, "") for k, v in rec.items() if k != "_urls"):
            out.append(rec)
    return out


ADDITIONAL_TYPE_MAP = [
    (r"large c(ommercial|&i)? ?dr|commercial dr|large commercial|no device", "Large C&I DR", "Commercial and/or Industrial"),
    (r"curtail", "Interruptible/Curtailment", "Commercial and/or Industrial"),
    (r"generator", "Standby generator", "Commercial and/or Industrial"),
    (r"\bev\b", "EV charging", None),
    (r"hms", "HEMS", "Residential"),
    (r"closed", "Closed program", None),
]


def classify_additional(comment, program):
    text = f"{comment or ''} {program or ''}".lower()
    if re.search(r"\bhms\b|multi-?fam", text):
        return "HEMS", "Residential"
    if "interruptible" in text or "inturruptible" in text:
        return "Interruptible/Curtailment", "Commercial and/or Industrial"
    for pat, ptype, cls in ADDITIONAL_TYPE_MAP:
        if re.search(pat, text):
            return ptype, cls
    return "Unclassified", None


def load_candidates() -> tuple[list[dict], list[dict]]:
    """Returns (screening rows incl. URLs, candidate records needing coding)."""
    path = p(CFG["inputs"]["screening"])
    screening = hyperlink_rows(path, "screening")
    cands = []
    for r in screening:
        passes = str(r.get("Passes screen")).lower() == "true"
        has_ev = str(r.get("Has events or incentives to flex load")).lower() == "true"
        if passes or not has_ev:
            continue
        cands.append({
            "state": r.get("State"), "pa_name": r.get("Program administator name"),
            "prog_name": r.get("Program name") or "C&I demand response (name to confirm)",
            "program_type": "Large C&I DR", "customer_class": "Commercial and/or Industrial",
            "technology_required": 0, "record_source": "Screening: failed automation screen",
            "notes": r.get("Flag for discussion"), "urls": " | ".join(r["_urls"]),
        })
    for r in hyperlink_rows(path, "additional_programs"):
        ptype, cls = classify_additional(r.get("Comments"), r.get("Program"))
        cands.append({
            "state": r.get("State"), "pa_name": r.get("Utility"), "prog_name": r.get("Program"),
            "program_type": ptype, "customer_class": cls,
            "technology_required": None, "record_source": "Screening: additional_programs list",
            "notes": r.get("Comments"), "urls": " | ".join(r["_urls"]),
            "program_status": "closed" if ptype == "Closed program" else None,
        })
    return screening, cands


# ----------------------------------------------------------------------------- matching
GENERIC = {"company", "co", "inc", "corp", "corporation", "the", "of", "and", "electric", "energy", "power",
           "utility", "utilities", "district", "light", "gas", "tx", "now", "part", "service", "public"}


def pa_tokens(s):
    return {t for t in norm(s).split() if t not in GENERIC}


def pa_match(a, b) -> bool:
    ta, tb = pa_tokens(a), pa_tokens(b)
    if not ta or not tb:
        return sim(a, b) >= 0.6
    return ta <= tb or tb <= ta or sim(a, b) >= 0.75


def name_score(a, b) -> float:
    """Max of string similarity and token containment (all candidate tokens found in the other name)."""
    ta = set(norm(a).replace("connected solutions", "connectedsolutions").split())
    tb = set(norm(b).replace("connected solutions", "connectedsolutions").split())
    contain = len(ta & tb) / len(ta) if len(ta) >= 2 else 0.0
    return max(sim(a, b), contain)


def match_coded(state, pa, prog, coded: pd.DataFrame, customer_class=None):
    """Best coded record for a candidate: same state, matching PA, compatible class; score = name similarity."""
    pool = coded[(coded.state == state) & coded.pa_name.map(lambda x: pa_match(pa, x))]
    if customer_class:
        pool = pool[pool.customer_class.isin([customer_class])]
    best, score = None, 0.0
    for idx, row in pool.iterrows():
        s = name_score(prog, row.prog_name)
        if s > score:
            best, score = idx, s
    return best, score


def attach_urls(coded: pd.DataFrame, screening: list[dict]) -> list[str]:
    coded["urls"] = ""
    log = []
    for r in screening:
        if not r["_urls"] or not r.get("State"):
            continue
        idx, s = match_coded(r["State"], r.get("Program administator name"), r.get("Program name"), coded,
                              "Commercial and/or Industrial")
        if idx is not None and s >= 0.75:
            coded.at[idx, "urls"] = " | ".join(r["_urls"])
            log.append(f"URL attached ({s:.2f}): {r['State']} {r.get('Program name')} -> {coded.at[idx, 'prog_name']}")
    return log


# ----------------------------------------------------------------------------- derive
def derive(df: pd.DataFrame) -> pd.DataFrame:
    df["region"] = df.state.map(region_of)
    df["notice_minutes_min"] = df.event_notification.map(parse_notice_minutes)
    df["notice_tier"] = df.notice_minutes_min.map(notice_tier)
    it = df.incentive_type.fillna("")
    df["has_upfront"] = it.str.contains("Upfront").astype(int).where(it != "")
    df["has_capacity"] = it.str.contains("etention").astype(int).where(it != "")
    df["has_performance"] = it.str.contains("erformance").astype(int).where(it != "")
    df["upfront_amount"] = df.incentive_upfront_amount_1.map(first_number)
    df["upfront_unit"] = df.incentive_upfront_unit_1
    df["capacity_amount"] = df.incentive_retention_amount_1.map(first_number)
    df["capacity_unit"] = df.incentive_retention_unit_1
    df["perf_amount"] = df.incentive_perf_amount_1.map(first_number)
    df["perf_unit"] = df.incentive_perf_unit_1
    months = df.apply(season_months, axis=1)
    df["capacity_usd_per_kw_yr"] = [per_kw_annual(a, u, m) for a, u, m in zip(df.capacity_amount, df.capacity_unit, months)]
    df["perf_usd_per_kw_yr"] = [per_kw_annual(a, u, m) for a, u, m in zip(df.perf_amount, df.perf_unit, months)]
    df["perf_usd_per_kwh"] = [per_kwh(a, u) for a, u in zip(df.perf_amount, df.perf_unit)]

    def window(r):
        s, e = r.get("event_hour_start_summer"), r.get("event_hour_end_summer")
        return f"{int(s):02d}:00-{int(e):02d}:00" if pd.notna(s) and pd.notna(e) else None

    df["event_window_summer"] = df.apply(window, axis=1)
    ind_types = set(CFG["industrial_program_types"])
    df["industrial_relevant"] = (
        (df.customer_class == "Commercial and/or Industrial") & df.program_type.isin(ind_types)
    ).astype(int)
    return df


# ----------------------------------------------------------------------------- manual coding
def sync_manual(cands: pd.DataFrame) -> pd.DataFrame:
    path = p(CFG["inputs"]["manual_coding"])
    cols = ["program_id", "state", "pa_name", "prog_name", "program_type", "customer_class", *MANUAL_META,
            *NEW_CODING_FIELDS, "event_notification", "event_hours_max", "event_count_max", "event_season",
            "incentive_type", "incentive_retention_amount_1", "incentive_retention_unit_1",
            "incentive_perf_amount_1", "incentive_perf_unit_1", "grid_emergency", "urls"]
    existing = pd.read_csv(path, dtype=str) if path.exists() else pd.DataFrame(columns=cols)
    new = cands[~cands.program_id.isin(existing.program_id)].copy()
    new["coding_status"] = "to_code"
    for c in cols:
        if c not in new:
            new[c] = None
    merged = pd.concat([existing, new[cols]], ignore_index=True)
    merged.to_csv(path, index=False)
    return merged


def apply_manual(df: pd.DataFrame, manual: pd.DataFrame) -> pd.DataFrame:
    df = df.set_index("program_id")
    for _, row in manual.iterrows():
        pid = row["program_id"]
        if pid not in df.index:
            continue
        for c, v in row.items():
            if c in ("program_id",) or pd.isna(v) or str(v).strip() == "":
                continue
            if c not in df.columns:
                df[c] = None
            num = pd.to_numeric(v, errors="coerce")
            df.loc[pid, c] = num if pd.notna(num) and c not in ("state", "notes", "coder", "coded_date") else v
    return df.reset_index()


# ----------------------------------------------------------------------------- main
def main():
    coded = load_lbnl()
    screening, cand_list = load_candidates()
    url_log = attach_urls(coded, screening)

    cands = pd.DataFrame(cand_list)
    cands = cands[cands.state.notna()].copy()
    dedup_log, keep = [], []
    for i, r in cands.iterrows():
        cls = r.customer_class if isinstance(r.customer_class, str) else None
        idx, s = match_coded(r.state, r.pa_name, r.prog_name, coded, cls)
        if idx is not None and s >= 0.75:
            dedup_log.append(f"Dropped duplicate ({s:.2f}): {r.state} | {r.pa_name} | {r.prog_name}  ==  {coded.at[idx, 'pa_name']} | {coded.at[idx, 'prog_name']}")
            if r.urls and not coded.at[idx, "urls"]:
                coded.at[idx, "urls"] = r.urls
        else:
            keep.append(i)
    cands = cands.loc[keep]
    # de-duplicate candidates against each other (same program listed in both screening sheets)
    seen, keep2 = [], []
    for i, r in cands.iterrows():
        dup = any(r.state == q.state and pa_match(r.pa_name, q.pa_name) and name_score(r.prog_name, q.prog_name) >= 0.75
                  for q in seen)
        if dup:
            dedup_log.append(f"Dropped candidate listed twice: {r.state} | {r.pa_name} | {r.prog_name}")
        else:
            seen.append(r); keep2.append(i)
    cands = cands.loc[keep2]
    cands["program_id"] = [pid(s, a, n, c, t) for s, a, n, c, t in zip(cands.state, cands.pa_name, cands.prog_name, cands.customer_class, cands.program_type)]
    cands = cands.drop_duplicates("program_id")

    manual = sync_manual(cands)

    df = pd.concat([coded, cands.drop(columns=["program_id"])], ignore_index=True)
    for c in NEW_CODING_FIELDS + ["notes"]:
        if c not in df:
            df[c] = None
    df["coding_status"] = df.coding_status.fillna("to_code")
    df["program_id"] = [pid(s, a, n, c, t) for s, a, n, c, t in zip(df.state, df.pa_name, df.prog_name, df.customer_class, df.program_type)]
    df = apply_manual(df, manual)
    df = derive(df)

    # ---- validation
    issues = []
    dup = df[df.program_id.duplicated(keep=False)]
    if len(dup):
        issues.append(f"{len(dup)} rows share a program_id (same state/PA/name): " + ", ".join(sorted(set(dup.program_id))[:10]))
    bad_state = df[df.region.isna()]
    if len(bad_state):
        issues.append(f"{len(bad_state)} rows with unmapped state: {sorted(set(bad_state.state.astype(str)))}")
    for c in ["capacity_usd_per_kw_yr", "perf_usd_per_kw_yr"]:
        hi = df[df[c] > 1000]
        if len(hi):
            issues.append(f"{c} > $1,000/kW-yr for: " + "; ".join(hi.prog_name.astype(str)))
    df = df.drop_duplicates("program_id", keep="first")

    out = df[[c for c in OUTPUT_FIELDS if c in df.columns]].copy()
    out = out.sort_values(["region", "state", "pa_name", "prog_name"], na_position="last")
    out.to_csv(p(CFG["outputs"]["programs_csv"]), index=False)
    p(CFG["outputs"]["programs_json"]).parent.mkdir(parents=True, exist_ok=True)
    records = json.loads(out.to_json(orient="records"))
    p(CFG["outputs"]["programs_json"]).write_text(json.dumps(
        {"generated": dt.date.today().isoformat(), "n": len(records), "records": records}, indent=0))
    queue = out[out.coding_status == "to_code"]
    queue.to_csv(p(CFG["outputs"]["coding_queue"]), index=False)

    ind = out[out.industrial_relevant == 1]
    lines = [
        f"# Dataset QA report ({dt.date.today().isoformat()})", "",
        f"- Total program records: **{len(out)}** ({(out.coding_status != 'to_code').sum()} coded, {len(queue)} awaiting coding)",
        f"- Industrial-relevant records: **{len(ind)}** ({(ind.coding_status != 'to_code').sum()} coded)",
        f"- Program administrators: {out.pa_name.nunique()}; states: {out.state.nunique()}", "",
        "## Industrial-relevant records by region and coding status", "",
        pd.crosstab(ind.region, ind.coding_status, margins=True).to_markdown(), "",
        "## Validation issues", "", *(f"- {i}" for i in issues or ["None"]), "",
        "## Candidate de-duplication (review)", "", *(f"- {l}" for l in dedup_log), "",
        "## URL attachment (review)", "", *(f"- {l}" for l in url_log), "",
    ]
    p(CFG["outputs"]["qa_report"]).write_text("\n".join(lines))
    print("\n".join(lines[:8]))


if __name__ == "__main__":
    sys.exit(main())
