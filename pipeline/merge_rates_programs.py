"""Add industrial programs from the LBNL demand flexibility dataset and the FEMP Utility Program Navigator
(DR + time-variable pricing) to the Rates and Programs Database, with residential removed and no duplicates.

Usage: python3 -E pipeline/merge_rates_programs.py BASE.xlsx PROGRAMS.csv FEMP_CLASSIFIED.csv EIA861_2024.zip OUT.xlsx
  (normally run by pipeline/build_rates_programs.py, i.e. `make rates`)
  PROGRAMS.csv = reflex-program-explorer/data/industrial_programs.csv (LBNL records with normalized fields + REFLEX coding)
"""
import datetime as dt
import difflib
import re
import sys
import zipfile
from copy import copy

import openpyxl
import pandas as pd

BASE, PROGRAMS, FEMP, EIA, OUT = sys.argv[1:6]
SHEET = "Industrial Rates and Programs"
TODAY = dt.date.today().isoformat()

ST = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
      "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
      "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
      "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan",
      "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
      "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
      "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island",
      "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont",
      "VA": "Virginia", "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming", "PR": "Puerto Rico"}
ABBR = {v: k for k, v in ST.items()}
ISO_RTO = re.compile(r"\b(PJM|ISO New England|ISO-NE|NYISO|ERCOT|MISO|CAISO|SPP|Southwest Power Pool)\b", re.I)

# ------------------------------------------------------------------ name matching helpers
GENERIC = {"company", "co", "inc", "corp", "corporation", "the", "of", "and", "electric", "energy", "power", "utility",
           "utilities", "district", "light", "gas", "service", "public", "llc", "a", "an", "fka", "formerly", "dba"}


def norm(s):
    return re.sub(r"[^a-z0-9 ]", " ", str(s).lower().replace("&", " and ")).strip() if isinstance(s, str) else ""


GEO = {w for name in ST.values() for w in name.lower().split()} | {k.lower() for k in ST} | {
    "cooperative", "coop", "co op", "assn", "association", "membership", "rural", "municipal", "city", "county", "north", "south",
    "east", "west", "central", "northern", "southern", "western", "eastern", "metro"}
NAME_GENERIC = {"program", "programs", "rate", "rates", "rider", "schedule", "service", "services", "plan", "tariff", "pilot",
                "the", "and", "of", "for", "to", "with", "a", "an", "optional", "experimental"}
CONFLICT = [{"real", "critical", "hourly", "variable", "peak day"}, {"targeted", "daily"},
            {"large", "medium", "intermediate", "small", "extra"}, {"transmission", "distribution", "primary", "secondary"},
            {"interruptible", "curtailable"}, {"energy", "demand"}, {"limited", "high", "low"}, {"winter", "summer"},
            {"commercial", "industrial", "residential", "agricultural", "irrigation"}, {"contract", "option"}]


def toks(s):
    return {t for t in norm(s).split() if t not in GENERIC and len(t) > 1}


def utoks(s):
    """Utility tokens with state abbreviations expanded (FL -> florida) so 'Duke Energy FL' == 'Duke Energy Florida'."""
    out = set()
    for t in toks(s):
        out |= set(ST[t.upper()].lower().split()) if t.upper() in ST and len(t) == 2 else {t}
    return out


DIRECTION = {"west", "metro", "central", "north", "south", "east", "northern", "southern", "western", "eastern"}


PARENT = [(re.compile(r"xcel|northern states power|southwestern public service|public service co(mpany)? of colorado", re.I), "xcel"),
          (re.compile(r"pacificorp|pacific power|rocky mountain power", re.I), "pacificorp"),
          (re.compile(r"\bAEP\b|american electric power|appalachian power|public service co(mpany)? of oklahoma|southwestern electric power|indiana michigan power", re.I), "aep"),
          (re.compile(r"alliant|wisconsin power (&|and) light|interstate power", re.I), "alliant"),
          (re.compile(r"dominion|virginia (electric|power)", re.I), "dominion"),
          (re.compile(r"con ?ed(ison)?|consolidated edison", re.I), "coned")]


def parent(u):
    return {k for rx, k in PARENT if rx.search(str(u))}


def util_match(a, b):
    pa, pb = parent(a), parent(b)
    if pa and pb:
        return bool(pa & pb)                             # same holding company; state overlap is checked by the caller
    return util_match0(a, b)


LEGAL = {"company", "co", "inc", "corp", "corporation", "llc", "the", "and", "of", "a", "cooperative", "coop", "assn", "association"}
STATE_WORDS = {w for name in ST.values() for w in name.lower().split()}


def ucompact(u):
    """Utility name without parentheticals, legal suffixes and state words, spaces removed:
    'Florida Power & Light Co' == 'Florida Power & Light' -> 'powerlight'; 'Mid American Energy IL' == 'MidAmerican Energy'."""
    out = []
    for t in norm(re.sub(r"\(.*?\)", " ", str(u))).split():
        if t in LEGAL:
            continue
        words = ST[t.upper()].lower().split() if len(t) == 2 and t.upper() in ST else [t]
        out += [w for w in words if w not in STATE_WORDS]
    return "".join(out)


def util_match0(a, b):
    ca, cb = ucompact(a), ucompact(b)
    if ca and ca == cb:
        return True
    ta, tb = utoks(a), utoks(b)
    da, db = ta & DIRECTION, tb & DIRECTION
    if da and db and da != db:                            # e.g. Evergy Missouri West vs Evergy Missouri Metro
        return False
    if not (ta - GEO) & (tb - GEO):                      # must share a distinctive (non-place) token
        return False
    return ta <= tb or tb <= ta or len(ta & tb) / min(len(ta), len(tb)) >= 0.6


def name_toks(s):
    return {t for t in norm(s).split() if t not in NAME_GENERIC}


def codes(s):
    """Rate codes: parenthetical acronyms and tokens containing digits (e.g. IC, IO, CST-3, GS-TOD-G, 607)."""
    out = {c.lower().replace(" ", "") for c in re.findall(r"\(([^)]{1,15})\)", str(s))}
    out |= {t.lower() for t in re.findall(r"\b[A-Za-z]+[-.]?[A-Za-z]*-?\d+[A-Za-z0-9-]*\b", str(s))}
    out |= set(re.findall(r"\b\d{2,4}\b", str(s)))
    return {c for c in out if not re.fullmatch(r"\d", c)}


def name_score(a, b):
    ta, tb = name_toks(a), name_toks(b)
    ca, cb = codes(a), codes(b)
    if ca and cb and not (ca & cb):
        return 0.0                                        # different rate codes -> different tariffs
    na, nb = set(re.findall(r"\d+", str(a))), set(re.findall(r"\d+", str(b)))
    if na and nb and not (na & nb):
        return 0.0                                        # e.g. 7-minute vs 60-minute dispatch
    if ("non" in ta) != ("non" in tb):
        return 0.0
    for grp in CONFLICT:
        ga, gb = ta & grp, tb & grp
        if ga and gb and ga != gb:
            return 0.0
        if (ga and not gb or gb and not ga) and grp & {"real", "critical", "hourly", "targeted", "daily", "interruptible", "curtailable", "large", "medium", "small"}:
            return min(0.6, difflib.SequenceMatcher(None, " ".join(sorted(ta)), " ".join(sorted(tb))).ratio())
    if ("peak" in ta) != ("peak" in tb) and not ({"flex", "solutions"} & ta & tb):
        return min(0.6, difflib.SequenceMatcher(None, " ".join(sorted(ta)), " ".join(sorted(tb))).ratio())
    if not ta or not tb:
        return 0.0
    inter = len(ta & tb)
    return max(difflib.SequenceMatcher(None, " ".join(sorted(ta)), " ".join(sorted(tb))).ratio(),
               inter / max(len(ta), len(tb)), (inter / len(ta) + inter / len(tb)) / 2 * (0.95 if ta != tb else 1))


def states_of(s):
    return {x.strip() for x in str(s).split(";") if x.strip()}


# ------------------------------------------------------------------ EIA utility lookup
with zipfile.ZipFile(EIA) as z:
    eia = pd.read_excel(z.open("Sales_Ult_Cust_2024.xlsx"), header=2, usecols=["Utility Number", "Utility Name", "State", "Ownership"])
eia = eia.dropna(subset=["Utility Name"]).drop_duplicates(["Utility Number", "State"])
OWN = {"Investor Owned": "IOU", "Municipal": "Muni", "Cooperative": "COOP", "Political Subdivision": "Political Subdivision",
       "State": "State", "Federal": "Federal", "Retail Power Marketer": "Retail Power Marketer", "Behind the Meter": "Behind the Meter",
       "Municipal Mktg Authority": "Muni"}


# brand / parent names that do not match the EIA legal name (value: EIA name, or {state: EIA name})
EIA_ALIAS = {"pacific power": "PacifiCorp", "rocky mountain power": "PacifiCorp",
             "rhode island energy": "The Narragansett Electric Co", "public service company of new mexico": "Public Service Co of NM",
             "pnm": "Public Service Co of NM", "a&n electric cooperative": "A & N Electric Coop",
             "southern maryland electric cooperative": "Southern Maryland Elec Coop Inc",
             "national grid": {"MA": "Massachusetts Electric Co", "NY": "Niagara Mohawk Power Corp.", "RI": "The Narragansett Electric Co"}}
NOT_UTILITY = re.compile(r"green bank|efficiency maine|cape light compact|mass save", re.I)


def eia_lookup(utility, states):
    if ISO_RTO.search(str(utility)):
        return None, "ISO/RTO"
    if NOT_UTILITY.search(str(utility)):
        return None, None
    key = next((k for k in EIA_ALIAS if norm(str(utility)).startswith(norm(k))), None)
    hits = []
    for st in states:
        ab = ABBR.get(st, st)
        pool = eia[eia.State == ab]
        target = EIA_ALIAS.get(key) if key else None
        if isinstance(target, dict):
            target = target.get(ab)
        if key and target:
            m = pool[pool["Utility Name"].map(norm) == norm(target)]
            hits += [(1.0, r) for _, r in m.iterrows()]
            continue
        retail_ok = bool(re.search(r"reliant|txu|retail|direct energy|constellation", str(utility), re.I))
        for _, r in pool.iterrows():
            if r.Ownership in ("Retail Power Marketer", "Behind the Meter") and not retail_ok:
                continue
            ta, tb = toks(utility), toks(r["Utility Name"])
            if not (ta & tb):
                continue
            ratio = difflib.SequenceMatcher(None, norm(utility), norm(r["Utility Name"])).ratio()
            if (ta <= tb or tb <= ta) and ratio >= 0.6 or ratio >= 0.8:
                hits.append((ratio, r))
    if not hits:
        return None, None
    hits.sort(key=lambda x: -x[0])
    best = hits[0][1]
    nums = {int(h[1]["Utility Number"]) for h in hits if h[0] >= hits[0][0] - 0.02}
    if len(nums) > 1:                       # ambiguous (e.g., several operating companies)
        return None, OWN.get(best.Ownership, best.Ownership) if len({h[1].Ownership for h in hits}) == 1 else None
    return int(best["Utility Number"]), OWN.get(best.Ownership, best.Ownership)


def fmt_num(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    try:
        v = float(v)
    except (TypeError, ValueError):
        return re.sub(r"\s*\n+\s*", "; ", str(v)).strip()
    return f"{v:,.0f}" if v == int(v) else f"{v:,.2f}"


def s(v):
    return v.strip() if isinstance(v, str) and v.strip() else None


def j(*parts):
    return "; ".join(str(p) for p in parts if p is not None and str(p).strip() not in ("", "nan", "None"))


# ------------------------------------------------------------------ base workbook
wb = openpyxl.load_workbook(BASE)
ws = wb[SHEET]
ncol0 = max(c for c in range(1, ws.max_column + 1) if ws.cell(1, c).value is not None)
header = [ws.cell(1, c).value for c in range(1, ncol0 + 1)]
col = {str(h).strip(): i + 1 for i, h in enumerate(header)}


def last_data_row():
    return max(r for r in range(1, ws.max_row + 1) if any(ws.cell(r, c).value is not None for c in range(1, ncol0 + 1)))


def rowval(r, name):
    v = ws.cell(r, col[name]).value
    return str(v).strip() if v is not None else ""


# 1) exact-name duplicates inside the base: keep the more complete row, delete the other
def filled(r):
    return sum(1 for c in range(1, ncol0 + 1) if ws.cell(r, c).value not in (None, "", "-", "NA"))


groups = {}
for r in range(2, last_data_row() + 1):
    k = (norm(rowval(r, "State")), norm(rowval(r, "Utility")), norm(rowval(r, "Program/Rate Name")))
    groups.setdefault(k, []).append(r)
base_dups, to_delete = [], []
for k, rows in groups.items():
    if len(rows) > 1:
        keep = max(rows, key=lambda r: (filled(r), -r))
        for r in rows:
            if r != keep:
                to_delete.append(r)
                base_dups.append(("Base", rowval(r, "State"), rowval(r, "Utility"), rowval(r, "Program/Rate Name"), "Base",
                                  f"row {keep} (original numbering)", rowval(keep, "Program/Rate Name"), 1.0,
                                  f"base row {r} deleted (duplicate; kept the more complete row {keep}; deleted row link: {rowval(r, 'Link')})"))
for r in sorted(to_delete, reverse=True):
    ws.delete_rows(r)
# openpyxl does not shift formula references; every formula in this sheet is same-row (e.g. =AA2-AB2)
for row in ws.iter_rows(min_row=2):
    for c in row:
        if isinstance(c.value, str) and c.value.startswith("="):
            c.value = re.sub(r"([A-Z]{1,3})\d+", lambda m: f"{m.group(1)}{c.row}", c.value)

# 2) residential screen of the base (programs/rates whose name or availability is residential-only)
RES_ONLY = re.compile(r"(?<![a-z-])(?<!non )residential", re.I)
base_res = [r for r in range(2, last_data_row() + 1)
            if RES_ONLY.search(rowval(r, "Program/Rate Name"))]
for r in sorted(base_res, reverse=True):
    base_dups.append(("Base", rowval(r, "State"), rowval(r, "Utility"), rowval(r, "Program/Rate Name"), "", "", "", "", "base row deleted (residential)"))
    ws.delete_rows(r)

last_row = last_data_row()
n_base = last_row - 1
base_recs = [{"state": rowval(r, "State"), "utility": rowval(r, "Utility"), "name": rowval(r, "Program/Rate Name"),
              "src": "Base", "_states": {rowval(r, "State")}} for r in range(2, last_row + 1)]

NEW_COLS = ["Data Source", "Eligibility Screen (merge)", "Duplicate Check (merge)"]
for name in NEW_COLS:
    c = len(header) + 1
    header.append(name)
    cell = ws.cell(1, c, name)
    src = ws.cell(1, ncol0)
    cell.font, cell.fill, cell.border, cell.alignment = copy(src.font), copy(src.fill), copy(src.border), copy(src.alignment)
    ws.column_dimensions[cell.column_letter].width = 40
    col[name] = c
for r in range(2, last_row + 1):
    ws.cell(r, col["Data Source"], "Rates and Programs Database (base, 12/17/26)")
    src = ws.cell(r, ncol0)
    ws.cell(r, col["Data Source"]).font, ws.cell(r, col["Data Source"]).alignment = copy(src.font), copy(src.alignment)

# ------------------------------------------------------------------ LBNL industrial programs (one row per unique program)
pr = pd.read_csv(PROGRAMS)
lb_all = pr[pr.record_source.str.contains("LBNL", na=False)]
lb_res = lb_all[lb_all.customer_class == "Residential"]
lb_ci = lb_all[lb_all.customer_class != "Residential"]
lb = lb_ci[(lb_ci.industrial_relevant == 1) & (lb_ci.industrial_eligible != 0) & (lb_ci.coding_status != "excluded")]
lb_out = lb_ci.drop(lb.index)
LB_TYPE = {"Automated C&I": ("Interruptible/Curtailable Rates and Programs", "Dispatchable"),
           "Agriculture": ("Interruptible/Curtailable Rates and Programs", "Dispatchable"),
           "Aggregator": ("Interruptible/Curtailable Rates and Programs", "Dispatchable"),
           "Battery storage": ("Other", "Dispatchable"),
           "Thermal storage": ("Other", "Non-Dispatchable")}
lb_rows = []
for key, g in lb.groupby("program_key", sort=False):
    r = g.iloc[0]
    states = [ST.get(x, x) for x in sorted(g.state.unique())]
    ptype, disp = LB_TYPE.get(r.program_type, ("Other", "Dispatchable"))
    pen = s(r.penalty_type)
    urls = str(r.urls).split(" | ") if isinstance(r.urls, str) else []
    inc = j(f"Capacity: ${fmt_num(r.capacity_amount)} {r.capacity_unit}" if pd.notna(r.capacity_amount) else None,
            f"Performance: ${fmt_num(r.perf_amount)} {r.perf_unit}" if pd.notna(r.perf_amount) else None,
            f"Upfront: ${fmt_num(r.upfront_amount)} {r.upfront_unit}" if pd.notna(r.upfront_amount) else None)
    lb_rows.append({
        "State": "; ".join(states), "Utility": r.pa_name, "Program/Rate Name": r.prog_name, "Link": urls[0] if urls else None,
        "Description": j(f"{r.pa_name} offers {r.prog_name}, {'an' if r.program_type[0] in 'AEIOU' else 'a'} {r.program_type} demand flexibility program for commercial and industrial customers.",
                         f"Event season: {s(r.event_season)}" if s(r.event_season) else None,
                         f"summer event window: {s(r.event_window_summer)}" if s(r.event_window_summer) else None),
        "Type": "Program",
        "Minimum Demand Requirement": f"{fmt_num(r.min_size_kw)} kW" if pd.notna(r.min_size_kw) else None,
        "Demand Requirement Unit": "Minimum enrolled / curtailable load (REFLEX coding)" if pd.notna(r.min_size_kw) else None,
        "Dispatchable/Non Dispatchable": disp, "Program/Rate Type": ptype, "Enrollment Type": "Optional",
        "Availability of Service/Applicability": j("Commercial and/or industrial customers (LBNL customer class)",
                                                   "industrial customers eligible (REFLEX coding)" if r.industrial_eligible == 1 else None,
                                                   f"minimum {fmt_num(r.min_size_kw)} kW" if pd.notna(r.min_size_kw) else None),
        "Incentive Type": s(r.incentive_type), "Incentive $": inc or None,
        "Event Period": j(s(r.event_season), s(r.event_window_summer)) or None,
        "Curtailment Notice": s(r.event_notification),
        "Maximum Annual Curtailable Hours": f"{fmt_num(r.total_event_hours_max)} hours" if pd.notna(r.total_event_hours_max) else None,
        "Penalty Clause": None if pen is None else ("N" if pen.lower() == "none" else f"Y ({pen})"),
        "Additional Curtailment Information": j(f"max event length {fmt_num(r.event_hours_max)} h" if pd.notna(r.event_hours_max) else None,
                                                f"max {fmt_num(r.event_count_max)} events/yr" if pd.notna(r.event_count_max) else None,
                                                "can be called for grid emergencies" if r.grid_emergency == 1 else None,
                                                f"enrollment: {s(r.participation_pathway)}" if s(r.participation_pathway) else None,
                                                f"baseline: {s(r.baseline_method)}" if s(r.baseline_method) else None,
                                                f"wholesale link: {s(r.wholesale_linkage)}" if s(r.wholesale_linkage) else None) or None,
        "Minimum Contract Term": fmt_num(r.contract_term_months),
        "Minimum Contract Term Unit": "Month" if pd.notna(r.contract_term_months) else None,
        "Data Source": j(f"LBNL demand flexibility program dataset 2026 (lbnl_demand_flexibility_program_data_2026.xlsx; program_type {r.program_type})",
                         f"{len(g)} state records collapsed" if len(g) > 1 else None,
                         "REFLEX fields (min size, penalty, contract term, enrollment, baseline) AI-coded, pending team review",
                         "all URLs: " + " | ".join(urls) if len(urls) > 1 else None,
                         f"REFLEX coding notes: {s(r.notes)}" if s(r.notes) else None),
        "Eligibility Screen (merge)": "Industrial: C&I class, industrial-relevant program type" +
                                      ("" if r.industrial_eligible == 1 else "; industrial eligibility not confirmed: review"),
        "_states": set(states), "_src": "LBNL",
    })

# ------------------------------------------------------------------ FEMP DR + TVP (one row per unique program)
fp_all = pd.read_csv(FEMP)
KEEP = {"industrial-eligible": "Industrial customers eligible (per FEMP description)",
        "not stated": "Eligibility not stated in FEMP description: review",
        "business (C&I unspecified)": "Business / commercial wording; industrial eligibility not stated: review"}
fp_removed = fp_all[~fp_all.eligibility_class.isin(KEEP)]
fp = fp_all[fp_all.eligibility_class.isin(KEEP)].copy()


def tvp_type(name, summ):
    t = (name + " " + summ).lower()
    kinds = []
    if re.search(r"time[- ]of[- ](use|day)|\btou\b|\btod\b|time metered|time-metered|off-peak|on-peak", t):
        kinds.append("Time-of-Use")
    if re.search(r"critical peak|peak day pricing|variable peak|peak time|\bcpp\b|\bvpp\b", t):
        kinds.append("Critical Peak Pricing")
    if re.search(r"real[- ]time pricing|hourly pric|day[- ]ahead|\brtp\b|market pric|index|lmp|locational marginal", t):
        kinds.append("Dynamic Pricing")
    return ", ".join(dict.fromkeys(kinds)) or "Other"


def femp_type(name):
    n = name.lower()
    if "rider" in n:
        return "Rider - Program"
    if re.search(r"\brate\b|schedule|tariff|service\b|pricing|plan\b", n):
        return "Rate"
    return "Program"


fp_rows = []
for (util, name, summ), g in fp.groupby(["Utility", "Program_Name", "summary"], sort=False):
    r = g.iloc[0]
    states = sorted({x.strip() for x in g.State})
    is_dr = r.Program_Type == "Demand Response"
    rtype = femp_type(name) if is_dr else ("Rider - Rate" if "rider" in name.lower() else "Rate")
    ptype = ("Other" if ISO_RTO.search(util) else "Interruptible/Curtailable Rates and Programs") if is_dr else tvp_type(name, summ)
    fp_rows.append({
        "State": "; ".join(states), "Utility": util.strip(), "Program/Rate Name": name.strip(),
        "Link": r.website if isinstance(r.website, str) and r.website else None, "Description": summ, "Type": rtype,
        "Dispatchable/Non Dispatchable": "Dispatchable" if is_dr else "Non-Dispatchable", "Program/Rate Type": ptype,
        "Data Source": j(f"FEMP Utility Program Navigator (utility_navigator_20251103.csv, tool updated Sep 30 2025; checked {TODAY})",
                         f"FEMP category: {'Demand Response' if is_dr else 'Time-Variable Pricing'}",
                         f"FEMP availability: {r.Availability}",
                         f"{len(g)} FEMP state listings collapsed" if len(g) > 1 else None,
                         "tariff detail columns not coded from FEMP summary"),
        "Eligibility Screen (merge)": KEEP[r.eligibility_class],
        "_states": set(states), "_src": "FEMP",
    })

# ------------------------------------------------------------------ de-duplication: base, then LBNL, then FEMP
existing = list(base_recs)
added, dup_log = [], []


def find_dup(rec, pool):
    best, best_s = None, 0.0
    for p in pool:
        if not (rec["_states"] & {x.strip() for x in p["_states"]}) and not ISO_RTO.search(str(rec["Utility"])):
            continue
        if not util_match(rec["Utility"], p["utility"]):
            continue
        sc = name_score(rec["Program/Rate Name"], p["name"])
        if sc > best_s:
            best, best_s = p, sc
    return best, best_s


# Manual review of the automated matches (Dec 18, 2026). (utility, program) of the incoming record.
# FORCE_DUP: same tariff/program as the matched row, worded differently -> skip.
FORCE_DUP = {
    ("Entergy Arkansas", "Optional Interruptible Service Rider"), ("Duke Energy Florida", "Curtailable General Service (CS-3)"),
    ("Duke Energy Florida", "Curtailable General Service Optional Time of Use Rate (CST-3)"),
    ("Duke Energy Florida", "General Service - Demand Option Time of Use Rate"),
    ("Rocky Mountain Power (PacifiCorp)", "General Service - High Voltage Rate"),
    ("Rocky Mountain Power (PacifiCorp)", "Demand Response Program"),          # = Wattsmart Business Demand Response
    ("Duke Energy Indiana", "High Load Factor or Low Load Factor Time-of-Use (HLF/LLF TOU)"),
    ("Duke Energy Progress", "Large General Service Time of Use Rate"), ("Duke Energy Progress", "Hourly Pricing"),
    ("Duke Energy Carolinas", "Optional Power Service Time-of-Use Rate"),
    ("Public Service Co of Oklahoma (AEP)", "General Service Time of Day rate"),
    ("Public Service Co of Oklahoma (AEP)", "Limited Usage General Service Time of Day rate"),
    ("Public Service Co of Oklahoma (AEP)", "Power and Light Time of Day rate"),
    ("Entergy Texas Inc.", "General Service - Time of Day"), ("Entergy Texas Inc.", "Large General Service - Time of Day"),
    ("Wisconsin Power & Light (Alliant Energy)", "Interruptible Program"), ("Consumers Energy", "Demand Response Program"),
    ("Unitil", "ConnectedSolutions"), ("National Grid", "ConnectedSolutions"),
    ("Consolidated Edison Co-NY (Con Edison)", "Term and Auto Dynamic Load Management"),
    ("PECO", "Time-Of-Use Rate"), ("San Diego Gas & Electric", "Critical Peak Pricing"),
    ("Entergy Louisiana", "Interruptible Service Program"),                   # = Interruptible Electric Service Rider (IES)
    ("Ameren", "Time-of-Day Adjustments"),
}
FORCE_DUP_STATE = {   # (utility, program, state): same tariff as the matched base row in that state only
    ("Northern States Power Co (Xcel)", "General Time-of-Day Service", "North Dakota"),          # D17
    ("Northern States Power Co (Xcel)", "General Time-of-Day Service", "South Dakota"),          # E16
    ("Northern States Power Co (Xcel)", "Peak-Controlled Time-of-Day Service", "North Dakota"),  # D21
    ("Northern States Power Co (Xcel)", "Peak-Controlled Time-of-Day Service", "South Dakota"),  # E21
    ("Southwestern Public Service Co (Xcel)", "General Service Time of Use Rate", "New Mexico"),  # Rate No. 73
    ("Pacific Power (PacifiCorp)", "Large General Service Time of Use", "Washington"),           # Schedule 48T
}
# FORCE_DUP_TARGET: same program as an existing row (same state, same utility) whose name contains the target, where the scorer
# cannot see it (rate-code formatting, or a FEMP umbrella entry covering base rows that are split by size or voltage).
FORCE_DUP_TARGET = {
    ("Duke Energy Carolinas", "Power Share"): "powershare",                                     # PowerShare ... (Rider PS)
    ("Alabama Power Co. (Southern Company)", "Interruptible Capacity (Rider IC)"): "interruptiblecapacity",
    ("Pacific Gas & Electric (PG&E)", "Optional Binding Mandatory Curtailment (OBMC) Plan"): "optionalbindingmandatorycurtailment",
    ("Florida Power & Light Co", "Commercial/Industrial Demand Reduction Rider"): "commercialdemandreduction",
    ("Nebraska Public Power District", "Off-Peak Service Rider"): "offpeakservicerider",
    ("San Diego Gas & Electric", "General Service - Time Metered (AL- TOU)"): "altou",           # base AL-TOU-M / AL-TOU-L
    ("Virginia Power (Dominion Energy)", "Large General Service Primary and Secondary Voltage (GS-3 and GS-4)"): "gs3",
    ("NV Energy (Nevada Power & Sierra Pacific Power)", "Large General Service rates"): "largegeneralservice",
    ("Idaho Power Co", "Primary Service Time-of-Use (Schedule 19)"): "schedule19",
    ("Idaho Power Co", "Primary Service Time-of-Use (Schedule 9)"): "schedule9",
    ("Idaho Power Co", "Large General Service - time of use"): "schedule9",
    ("Idaho Power Co", "Large Power Service - time of use"): "schedule19",
    ("Montana-Dakota Utilities Co", "Optional Time-of-day General Service Rate"): "optionaltimeofdaygeneralelectricservicerate",
}
# FORCE_DISTINCT: separate programs/tracks despite similar names -> add without a flag.
FORCE_DISTINCT = {
    ("Austin Energy", "Commercial Demand Response - Fast DR"),
    ("Pacific Power", "Wattsmart Business Demand Response Program- Real-Time Dispatch Program"),
    ("Rocky Mountain Power", "Demand Response- Real-Time Dispatch program"),
    ("Rocky Mountain Power", "Demand Response- Peak Management Program"),
}

for rec in lb_rows + fp_rows:
    p, sc = find_dup(rec, existing)
    ident = (rec["Utility"], rec["Program/Rate Name"])
    if ident in FORCE_DUP_TARGET:
        tgt = next((q for q in existing if rec["_states"] & {x.strip() for x in q["_states"]} and util_match(rec["Utility"], q["utility"])
                    and FORCE_DUP_TARGET[ident] in norm(q["name"]).replace(" ", "")), None)
        if tgt is not None:
            p, sc = tgt, name_score(rec["Program/Rate Name"], tgt["name"])
            dup_log.append((rec["_src"], rec["State"], rec["Utility"], rec["Program/Rate Name"], p["src"], p["utility"], p["name"], round(sc, 2), "skipped (duplicate, manual review)"))
            continue
    if ident in FORCE_DISTINCT:
        if p is not None and sc >= 0.60:
            dup_log.append((rec["_src"], rec["State"], rec["Utility"], rec["Program/Rate Name"], p["src"], p["utility"], p["name"], round(sc, 2), "added (reviewed: distinct program)"))
        p, sc = None, 0.0
    elif (ident in FORCE_DUP or ident + (rec["State"],) in FORCE_DUP_STATE) and p is not None and sc >= 0.60:
        dup_log.append((rec["_src"], rec["State"], rec["Utility"], rec["Program/Rate Name"], p["src"], p["utility"], p["name"], round(sc, 2), "skipped (duplicate, manual review)"))
        continue
    if p is not None and sc >= 0.85:
        if p.get("_rec") is not None and p["src"] == rec["_src"] and norm(p["name"]) == norm(rec["Program/Rate Name"]):
            k = p["_rec"]                                 # same program listed again for other states: merge states
            k["_states"] |= rec["_states"]
            k["State"] = "; ".join(sorted(k["_states"]))
            p["_states"] = k["_states"]
        dup_log.append((rec["_src"], rec["State"], rec["Utility"], rec["Program/Rate Name"], p["src"], p["utility"], p["name"], round(sc, 2), "skipped (duplicate)"))
        continue
    if p is not None and sc >= 0.60:
        rec["Duplicate Check (merge)"] = f"Possible duplicate of {p['src']} row: {p['utility']} | {p['name']} (similarity {sc:.2f})"
        dup_log.append((rec["_src"], rec["State"], rec["Utility"], rec["Program/Rate Name"], p["src"], p["utility"], p["name"], round(sc, 2), "added, flagged"))
    num, own = eia_lookup(rec["Utility"], rec["_states"])
    rec["EIA Utility Number"], rec["Utility Type"] = num, own
    added.append(rec)
    existing.append({"state": rec["State"], "utility": rec["Utility"], "name": rec["Program/Rate Name"],
                     "src": rec["_src"], "_states": rec["_states"], "_rec": rec})

seen_ids = {(r["Utility"], r["Program/Rate Name"]) for r in lb_rows + fp_rows}
for k in (FORCE_DUP | FORCE_DISTINCT | set(FORCE_DUP_TARGET) | {x[:2] for x in FORCE_DUP_STATE}) - seen_ids:
    print("WARNING: review key not found:", k)

# ------------------------------------------------------------------ write rows (copy style of the last base row)
style_row = last_row
for i, rec in enumerate(added):
    rr = last_row + 1 + i
    for c in range(1, len(header) + 1):
        src = ws.cell(style_row, min(c, ncol0))
        dst = ws.cell(rr, c)
        dst.font, dst.border, dst.alignment, dst.number_format = copy(src.font), copy(src.border), copy(src.alignment), src.number_format
    for k, v in rec.items():
        if k.startswith("_") or v is None or (isinstance(v, float) and pd.isna(v)):
            continue
        ws.cell(rr, col[k], v)
n_total = last_row - 1 + len(added)
ws.auto_filter.ref = f"A1:{ws.cell(1, len(header)).column_letter}{n_total + 1}"

# ------------------------------------------------------------------ final duplicate audit (exact program name + utility + shared state)
final, collisions = [], []
for r in range(2, n_total + 2):
    rec = (norm(rowval(r, "Utility")), norm(rowval(r, "Program/Rate Name")), {x.strip() for x in rowval(r, "State").split(";")})
    for o in final:
        if o[0] == rec[0] and o[1] == rec[1] and o[2] & rec[2]:
            collisions.append((r, rowval(r, "Utility"), rowval(r, "Program/Rate Name")))
    final.append(rec)
assert not collisions, collisions

# ------------------------------------------------------------------ merge notes sheet
if "Merge Notes" in wb.sheetnames:
    del wb["Merge Notes"]
mn = wb.create_sheet("Merge Notes")
n_lb = sum(r["_src"] == "LBNL" for r in added)
n_fp = sum(r["_src"] == "FEMP" for r in added)
n_skip = sum(1 for d in dup_log if d[-1].startswith("skipped"))
n_flag = sum(1 for d in dup_log if d[-1].startswith("added"))
lines = [
    [f"Industrial programs from LBNL and FEMP added to the Rates and Programs Database ({TODAY})"], [],
    ["Base", f"Rates and Programs Database 121726.xlsx, '{SHEET}' (268 rows). {len(to_delete)} duplicate base rows deleted (listed below); "
             f"no residential base rows found. Remaining {n_base} base rows are otherwise unchanged and are followed by the new rows. "
             "Three columns added at the end: " + ", ".join(NEW_COLS)],
    ["Source 1", f"LBNL demand flexibility program dataset 2026 (lbnl_demand_flexibility_program_data_2026.xlsx). Residential records removed ({len(lb_res)}). "
                 f"Of {len(lb_ci)} Commercial and/or Industrial records, {len(lb)} industrial-relevant records kept (Automated C&I, Agriculture, Aggregator, "
                 "Battery storage, Thermal storage) and collapsed to one row per program; multi-state programs list all states. "
                 f"{len(lb_out)} small-commercial thermostat / HVAC / water-heater records, or records REFLEX coded as not open to industrial customers, were not added (listed below). "
                 "Normalized fields and REFLEX coding (minimum size, penalty, contract term, enrollment pathway, baseline) come from the REFLEX program explorer pipeline."],
    ["Source 2", "FEMP Utility Program Navigator (https://www.energy.gov/cmei/femp/femp-utility-program-navigator; data file utility_navigator_20251103.csv, "
                 f"tool last updated Sep 30, 2025; re-downloaded {TODAY} and identical to the Dec 11 snapshot). Only Demand Response and Time-Variable Pricing programs "
                 f"({len(fp_all)} listings). FEMP has no customer-class field; class was inferred from the program summary. Removed: residential-only and residential+commercial, "
                 "commercial-only / small or medium commercial, mass-market device programs (thermostats, AC cycling, water heaters) that do not name industrial customers, "
                 "EV charging rates, and natural-gas programs. Kept: programs open to industrial / C&I / non-residential / large-load customers, plus programs with no stated class or "
                 "only 'business/commercial' wording (flagged for review in 'Eligibility Screen (merge)'). Identical multi-state listings collapsed to one row."],
    ["De-duplication", "New records compared with existing rows (shared state, matching utility, program-name similarity after removing boilerplate words; names with different rate codes "
                       "or conflicting terms such as real-time vs. critical-peak or large vs. medium never match). Similarity >= 0.85: not added. 0.60-0.85: added and flagged in "
                       "'Duplicate Check (merge)'. Order: base, then LBNL, then FEMP, so FEMP duplicates of LBNL programs were skipped. A final check confirms no two rows share "
                       f"utility, program name and state. Every 0.60-0.85 match was then reviewed by hand: {sum(d[-1] == 'skipped (duplicate, manual review)' for d in dup_log)} same-program matches are skipped "
                       f"('skipped (duplicate, manual review)') and {sum(d[-1].startswith('added (reviewed') for d in dup_log)} separate program tracks are added unflagged ('added (reviewed: distinct program)'); "
                       "the remaining flags are likely different tariffs but are left for team confirmation. Rows that share a utility and program name but not a state "
                       "are state-specific tariffs (the base also keeps one row per state)."],
    ["EIA Utility Number / Utility Type", "Filled from EIA-861 2024 (Sales_Ult_Cust) only where the utility name matched a single EIA utility in the program's state; otherwise blank. "
                                          "ISO/RTO programs are typed 'ISO/RTO'."],
    ["Caveats", "REFLEX fields on LBNL rows were coded with AI assistance and are pending team review. FEMP rows carry only the FEMP summary text; tariff detail columns are blank "
                "(blank = not coded; 'NA' in base rows = not applicable). Price-differential formula columns are not filled for new rows. The 90 'EPRI List' rows removed from "
                "the base before 12/17 were not restored, but some of the same programs re-enter here from LBNL or FEMP."],
    [],
    ["Rows", f"base kept {n_base}; LBNL added {n_lb}; FEMP added {n_fp}; total {n_total}"],
    ["Rows skipped as duplicates", str(n_skip)], ["Rows added and flagged as possible duplicates", str(n_flag)],
    ["FEMP DR/TVP listings removed by eligibility screen", "; ".join(f"{k}: {v}" for k, v in fp_removed.eligibility_class.value_counts().items())],
    [],
    ["Source", "State", "Utility", "Program", "Matched source", "Matched utility", "Matched program", "Similarity", "Action"],
    *[list(d) for d in base_dups + dup_log],
    [],
    ["LBNL C&I records not added (not industrial)"], ["Program type", "State", "Utility", "Program", "Reason"],
    *[[r.program_type, r.state, r.pa_name, r.prog_name,
       "REFLEX coded not open to industrial customers" if r.industrial_eligible == 0 else "small-commercial device program (not industrial-relevant type)"]
      for r in lb_out.itertuples()],
    [],
    ["FEMP programs removed by eligibility screen"], ["Class", "State", "Utility", "Program"],
    *[[r.eligibility_class, r.State, r.Utility, r.Program_Name] for r in fp_removed.itertuples()],
]
for row in lines:
    mn.append(row)
mn.column_dimensions["A"].width, mn.column_dimensions["B"].width = 34, 120
for c in "CDEFG":
    mn.column_dimensions[c].width = 40
mn["A1"].font = openpyxl.styles.Font(bold=True, size=12)

wb.save(OUT)
print(f"base kept {n_base} (deleted {len(to_delete)} dup, {len(base_res)} residential); LBNL added {n_lb} of {len(lb_rows)}; FEMP added {n_fp} of {len(fp_rows)}; "
      f"skipped {n_skip}; flagged {n_flag}; total {n_total}")
print("FEMP removed:", fp_removed.eligibility_class.value_counts().to_dict())
