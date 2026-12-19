"""Parse the FEMP Utility Program Navigator CSV (DR + TVP) and classify customer eligibility from summary text."""
import html
import re
import sys

import pandas as pd

SRC, OUT = sys.argv[1], sys.argv[2]
d = pd.read_csv(SRC, encoding_errors="replace")
d = d[d.Program_Type.isin(["Demand Response", "TVP"])].copy()


def field(t, name):
    m = re.search(rf"<th>{re.escape(name)}</th>\s*<td>(.*?)</td>", t, re.S)
    return m.group(1) if m else ""


def text(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


d["summary"] = d.Description.map(lambda t: text(field(t, "Program Summary")))
d["website"] = d.Description.map(lambda t: (re.findall(r'href="([^"]+)"', field(t, "Website")) or [""])[0].strip())

IND = r"industrial|c&i|c & i|non-?residential|large (general|power|commercial and industrial|business|customer|load|user|demand)|" \
      r"general service|large-?load|federal|government|institution|manufactur|agricultur|irrigation|pumping|" \
      r"customers? with (a )?(peak |maximum |minimum |monthly |billing |average )*(demand|load)s? (of|greater|above|at least|over|exceeding)|" \
      r"\d[\d,]* ?(kw|kva|mw)|transmission (level|service|voltage)|primary (voltage|service)|all (non-residential |business |commercial and industrial )?customers"
RES = r"residential|homeowner|household|home "
COM_ONLY = r"small (business|commercial|general service)|small (c&i|commercial and industrial)"
BUS = r"business|commercial"


def classify(s):
    t = s.lower()
    ind, res, bus = bool(re.search(IND, t)), bool(re.search(RES, t)), bool(re.search(BUS, t))
    small = bool(re.search(COM_ONLY, t))
    if ind and not (small and not re.search(r"industrial|large|non-?residential|c&i", t)):
        return "industrial-eligible"
    if small:
        return "commercial-only"
    if res and not bus:
        return "residential-only"
    if bus and res:
        return "residential+commercial"
    if bus:
        return "business (C&I unspecified)"
    return "not stated"


d["eligibility_class"] = d.summary.map(classify)
d.to_csv(OUT, index=False)
print(d.eligibility_class.value_counts().to_string())
print(pd.crosstab(d.eligibility_class, d.Program_Type))

# ---- refinements: mass-market device programs are commercial-only unless industrial is named; gas programs out of scope
DEVICE = r"thermostat|air[- ]condition|a/c |ac cycling|cycl(e|ing) (their |the )?(air|ac|central)|heat pump|water heater|pool pump|\bdlc\b|direct load control|tons? (or less|of cooling)"
GAS = r"natural gas|\bgas (system|rate|customers|supply|curtail|interrupt)|interruptible gas|therms?\b|dekatherm|\bdth\b"


def refine(r):
    t = (r.summary + " " + r.Program_Name).lower()
    name = r.Program_Name.lower()
    if re.search(r"\bgas\b", name) or (re.search(r"natural gas costs|go off the gas system", t)):
        return "natural gas (out of scope)"
    if re.search(r"electric vehicle|\bev\b|ev charg|smartcharge|optimize your charge|electric for fleet|plug-in", name):
        return "EV charging rate (out of scope)"
    if re.search(r"small and medium|medium (commercial|general service|business)|small general|small and mid", t) and not re.search(r"industrial|large|non-?residential|c&i", t):
        return "commercial-only"
    if re.search(DEVICE, t) and not re.search(r"industrial|large (general|power|commercial and industrial|load)|non-?residential|c&i", t):
        return "commercial-only (mass-market device)"
    return r.eligibility_class


d["eligibility_class"] = d.apply(refine, axis=1)
d.to_csv(OUT, index=False)
print("\nrefined:\n" + d.eligibility_class.value_counts().to_string())
