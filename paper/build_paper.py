"""Build the conference paper draft (Word) from analysis/results.json and figures.

Every number in the text is read from results.json so the paper regenerates when data change.
Run from the repository root:  python3 paper/build_paper.py
"""
from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "analysis" / "results.json").read_text())
FIG = ROOT / "analysis" / "figures"
D, E, C, K, P = R["dataset"], R["eia"], R["characteristics"], R["clusters"], R["price_of_speed"]
CL, EV, NT = R["classifier"], R["events"], R["notice_tiers"]
RF = R["reflex_fields"]
SRC = D["industrial_unique_by_source"]
REGU = D["industrial_unique_by_region"]
N = D["industrial_unique_programs"]
TT = E["trend_tests_2014_2024"]
FC = E["forecasts"]


def pc(n, d=N):
    return f"{round(100 * n / d)}%"


def gw(mw):
    return f"{mw / 1000:.1f} GW"


doc = Document()
st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(11)
for s in ("Heading 1", "Heading 2"):
    doc.styles[s].font.name = "Times New Roman"
    doc.styles[s].font.color.rgb = RGBColor(0, 0, 0)
doc.styles["Heading 1"].font.size = Pt(13)
doc.styles["Heading 2"].font.size = Pt(11.5)
for sec in doc.sections:
    sec.left_margin = sec.right_margin = Inches(1)
    sec.top_margin = sec.bottom_margin = Inches(1)

fig_no = [0]
tab_no = [0]


def para(text, bold=False, italic=False, align=None, size=None, space_after=6):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold, r.italic = bold, italic
    if size:
        r.font.size = Pt(size)
    if align:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    return p


def bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    p.add_run(text)
    p.paragraph_format.space_after = Pt(2)


def figure(name, caption, width=6.0):
    fig_no[0] += 1
    doc.add_picture(str(FIG / f"{name}.png"), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    para(f"Figure {fig_no[0]}. {caption}", italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=9.5, space_after=10)
    return fig_no[0]


def table(caption, header, rows, widths=None):
    tab_no[0] += 1
    para(f"Table {tab_no[0]}. {caption}", bold=True, size=9.5, space_after=3)
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Light Grid Accent 1"
    for i, h in enumerate(header):
        t.rows[0].cells[i].text = h
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = str(v)
    for row in t.rows:
        for i, c in enumerate(row.cells):
            for p in c.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)
            if widths:
                c.width = Inches(widths[i])
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return tab_no[0]


# ------------------------------------------------------------------ front matter
para("DRAFT for internal review: prepared for the 2027 ACEEE Summer Study on Energy Efficiency in Industry "
     "(Track 4, Energy System Transitions; alt. Track 1, Site Energy Management)", italic=True, size=9)
para("Paying for Industrial Flexibility: What Utility Program Design and a Decade of Reporting Say About the Future of "
     "Industrial Demand Response Programs", bold=True, size=15, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
para("[Author names and affiliations to be confirmed: REFLEX Task 2.6 team, Lawrence Berkeley National Laboratory]",
     italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=10, space_after=12)

doc.add_heading("Abstract", level=1)
para(
    f"Industrial customers provide roughly half of the demand response (DR) capability that U.S. utilities report, yet "
    f"program design for this segment is poorly documented and its trajectory is unclear as large new loads arrive. We "
    f"combine (1) a characteristics database of {N} utility demand flexibility programs open to commercial and industrial "
    f"(C&I) customers, built with a repeatable pipeline from the LBNL demand flexibility program dataset and a REFLEX "
    f"screening of automated C&I programs, with (2) a utility-by-state panel of EIA Form 861 DR data for "
    f"{E['years'][0]}-{E['years'][1]}. Descriptively, C&I programs cluster around 3-4 hour events, summer seasons and "
    f"performance-based payments; {pc(NT['None / real-time'] + NT['Under 1 hour'])} allow dispatch with under one hour of notice. "
    f"Unsupervised learning recovers {K['k']} design archetypes that cut across technology types (adjusted Rand index vs. program "
    f"type = {K['ari_vs_program_type']}), and a random forest separates C&I from residential designs with moderate accuracy "
    f"(ROC AUC {CL['auc_rf_mean']:.2f}). In EIA data, reported industrial potential peak savings declined from "
    f"{gw(TT['potential_mw_ind']['first'])} (2014) to {gw(TT['potential_mw_ind']['last'])} (2024), partly a reporting artifact "
    f"(a balanced panel of consistent reporters declines from {gw(TT['potential_mw_ind_balanced']['first'])} to "
    f"{gw(TT['potential_mw_ind_balanced']['last'])}, not significant), while incentive spending per kW "
    f"rose from ${TT['usd_per_kw_potential_ind']['first']:.0f} to ${TT['usd_per_kw_potential_ind']['last']:.0f}/kW-yr. Backtested "
    f"forecasts project roughly flat-to-declining reported capability through 2030 absent design change. We discuss what this "
    f"implies for program designs that can attract new and existing industrial flexibility, and release the data and an "
    f"interactive explorer.", size=10.5)

# ------------------------------------------------------------------ 1 introduction
doc.add_heading("1. Introduction", level=1)
para(
    "Load growth from data centers, electrification and reshored manufacturing has renewed interest in industrial load "
    "flexibility as a fast, low-cost resource (Specian and Aquino 2026; Razdan, Downing and White 2025). Industrial "
    "facilities have long participated in interruptible rates and utility DR programs, and in restructured markets through "
    "RTO/ISO products. Yet participation has not grown at the pace that technical-potential studies suggest, owing to "
    "economic, market, regulatory, technological and organizational barriers (Leinauer et al. 2022; Johnson, Fraser and York "
    "2024; ESIG 2025; DNV 2026).")
para(
    "A companion REFLEX technical brief characterized retail rates that encourage industrial flexibility (Holecek, Cook and "
    "Mims Frick 2026). This paper turns to programs, i.e., structured offerings in which a customer provides a flexibility "
    "service in exchange for compensation, and asks three questions:")
bullet("RQ1 (descriptive): How are utility programs open to industrial customers designed today: notice, event limits, "
       "seasons, and payment structure?")
bullet("RQ2 (machine learning): Do program designs fall into a small number of data-driven archetypes, and what design "
       "features distinguish C&I programs from residential ones?")
bullet("RQ3 (forecasting): What does a decade of utility reporting imply for the trajectory of industrial DR programs "
       "through 2030?")

# ------------------------------------------------------------------ 2 data & methods
doc.add_heading("2. Data and Methods", level=1)
doc.add_heading("2.1 Program characteristics database (repeatable pipeline)", level=2)
para(
    f"We start from the LBNL demand flexibility program dataset (2026), which codes 71 fields for each program (eligibility, "
    f"event rules, notification, incentives). A scripted pipeline (i) loads the coded records; (ii) loads the REFLEX "
    f"screening workbook of automated C&I programs, attaching source URLs and adding programs that failed the dataset's "
    f"enabling-technology screen or were listed as additional candidates; (iii) de-duplicates candidates against coded "
    f"records using state, program administrator (PA) token matching and fuzzy name similarity; (iv) seeds a "
    f"team-maintained coding file whose entries override pipeline values on every run; and (v) derives standardized "
    f"fields (region, shortest notice in minutes, notice tier, incentive components, and payments normalized to $/kW-yr). "
    f"A QA report lists every automated match for human review. The current build contains {D['records_total']} records: "
    f"{D['records_coded']} coded, {D['records_to_code']} awaiting coding and {D['excluded']} excluded (duplicates, closed or "
    f"out-of-scope programs). Programs added by REFLEX, and the REFLEX industrial fields (industrial eligibility, minimum "
    f"size, participation pathway, non-performance penalty, baseline method, contract term, status and wholesale-market "
    f"linkage), were coded from utility program pages, tariffs and manuals with AI assistance and are pending team "
    f"verification.")
para(
    f"Our analysis sample is the set of coded C&I-class programs of types plausibly used by industrial sites (automated C&I "
    f"DR, large C&I curtailment DR, interruptible riders, standby-generator programs, agricultural/irrigation load control, "
    f"C&I battery and thermal storage, and aggregator programs), excluding small-commercial thermostat, HVAC and "
    f"water-heater programs and any program coded as closed to industrial customers. This yields {D['industrial_records']} "
    f"program-by-state records, or {N} unique programs from {D['industrial_pas']} PAs in {D['industrial_states']} states: "
    f"{SRC.get('LBNL', 0)} from the LBNL dataset and {SRC.get('REFLEX-added', 0)} added by REFLEX, {D['technology_not_required']} "
    f"of them manual-curtailment programs that the LBNL enabling-technology screen excludes."
    + (f" A further {D['industrial_queue']} industrial-relevant records are identified but not yet coded." if D['industrial_queue'] else ""))
doc.add_heading("2.2 EIA Form 861 demand response panel", level=2)
para(
    f"We download EIA-861 annual files for {E['years'][0]}-{E['years'][1]} and assemble a utility-by-state panel of DR "
    f"enrollment, potential and actual peak demand savings (MW), and customer incentive spending by sector. Because "
    f"reporting changes over time, we also build a balanced panel of the {E['balanced_panel_utility_states']} utility-state "
    f"pairs that report industrial potential savings in every year. Two reporting artifacts matter: 2013 industrial "
    f"enrollment is an outlier, so trend tests use 2014-2024; and Southern California Edison reported "
    f"{E['sce_potential_mw_ind'].get('2014', 0):,.0f} MW of industrial potential in 2014 but "
    f"{E['sce_potential_mw_ind'].get('2016', 0):,.0f} MW in 2016, with PG&E absent after 2016. Industrial DR enrolled "
    f"directly in RTO/ISO markets through curtailment service providers is largely outside utility EIA-861 reporting.")
doc.add_heading("2.3 Analysis methods", level=2)
bullet("Descriptive statistics on unique programs (multi-state programs counted once).")
bullet(f"Price of speed: Spearman rank correlation and a log-log OLS (HC1 errors) of normalized payment ($/kW-yr) on "
       f"shortest notice (n = {P['n']}).")
bullet(f"Supervised learning: random forest (500 trees) and L2-regularized logistic regression classifying C&I vs. "
       f"residential programs from 15 design features on all {CL['n']} coded LBNL "
       f"records; 5-fold stratified cross-validation repeated 10 times; permutation importance (Pedregosa et al. 2011).")
bullet("Unsupervised learning: k-means on standardized design features with missing-value indicators; k chosen by "
       "silhouette among solutions with 3-6 clusters and at least 3 programs per cluster; stability via 100 bootstrap refits "
       "(adjusted Rand index, ARI).")
bullet("Trends and forecasts: Kendall's tau and Theil-Sen slopes for 2014-2024; for each series we compare a linear "
       "trend, damped Holt exponential smoothing and a naive model on a 3-year holdout, then refit the best model on all data "
       "to forecast 2025-2030 with 80% intervals (Seabold and Perktold 2010).")

# ------------------------------------------------------------------ 3 results
doc.add_heading("3. Results", level=1)
doc.add_heading("3.1 How industrial-relevant programs are designed (RQ1)", level=2)
f1 = figure("fig1_type_by_region", "Industrial-relevant C&I program records by region and type"
            + ("; hatched segments are identified programs awaiting coding." if D["industrial_queue"] else "."))
TY = D["industrial_unique_by_type"]
para(
    f"Coverage remains uneven (Figure {f1}). The LBNL source dataset has no industrial-relevant programs in the "
    f"Midwest/Central region and only two in Texas; REFLEX additions bring them to {REGU.get('Midwest/Central', 0)} and "
    f"{REGU.get('Texas', 0)} unique programs, against {REGU.get('West', 0)} in the West and "
    f"{REGU.get('Northeast/Mid-Atlantic', 0)} in the Northeast/Mid-Atlantic. Automated C&I DR is the most common type "
    f"({TY.get('Automated C&I', 0)} programs), followed by large C&I curtailment DR ({TY.get('Large C&I DR', 0)}), C&I battery "
    f"storage ({TY.get('Battery storage', 0)}) and irrigation load control ({TY.get('Agriculture', 0)}).")
rows = [[k, v, pc(v)] for k, v in sorted(C.items(), key=lambda x: -x[1])]
table(f"Prevalence of design characteristics among industrial-relevant programs (N={N} unique programs)",
      ["Characteristic", "Programs", "Share"], rows, [3.6, 1.0, 1.0])
para(
    f"Performance payments are the most common incentive ({pc(C['Performance payment'])}), ahead of capacity/reservation "
    f"payments ({pc(C['Capacity / reservation payment'])}) and upfront enablement payments ({pc(C['Upfront / enablement payment'])}), "
    f"which occur mostly in storage programs. {pc(C['Customer may opt out of events'])} of programs allow customers to opt out of events, and "
    f"{pc(C['Requires a specific rate/tariff'])} require enrollment in a specific rate. This is a direct link between program and rate design. "
    f"Events are short and standardized: {EV['event_hours_3to4_share']}% of programs that specify a maximum event length "
    f"cap it at 3-4 hours (median {EV['event_hours_median']:.0f} h, n = {EV['event_hours_n']}), while annual event limits "
    f"vary widely from {EV['event_count_min']:.0f} to {EV['event_count_max']:.0f} (median {EV['event_count_median']:.0f}).")
f2 = figure("fig2_notice_tiers", "Shortest advance notice allowed by each program.", 5.6)
para(
    f"Notice terms span the full range (Figure {f2}): {NT['Day-ahead']} programs give day-ahead notice, {NT['1-4 hours']} give "
    f"one to four hours, and {NT['None / real-time'] + NT['Under 1 hour']} can dispatch with less than one hour, including "
    f"real-time options with no notice. {pc(NT['Not specified'])} do not publish notice terms at all, a transparency gap "
    f"that matters to risk-averse industrial operators.")
f4 = figure("fig4_price_of_speed", "Normalized payment vs. shortest notice. Dashed line: log-log OLS fit.", 5.6)
para(
    f"Across programs we find no robust relationship between payment level and notice (Spearman rho = {P['spearman_rho']}, "
    f"p = {P['spearman_p']}; log-log slope {P['log_log_slope']}, p = {P['log_log_slope_p']}; Figure {f4}), although the median "
    f"payment for programs allowing under one hour of notice (${P['median_usd_kw_yr_under_1hr']:.0f}/kW-yr) is "
    f"{P['median_usd_kw_yr_under_1hr'] / P['median_usd_kw_yr_1hr_plus']:.1f} times that of "
    f"slower programs (${P['median_usd_kw_yr_1hr_plus']:.0f}/kW-yr). Within single utilities, by contrast, payments rise "
    f"monotonically with speed: Pacific Power's Wattsmart Business DR pays $30, $75 and $85/kW-yr for 60-minute, 7-minute "
    f"and real-time dispatch. The value of speed appears to be priced within menus but not consistently across utilities. "
    f"That is an opportunity for more transparent, value-based program pricing.")
pp, pen, msz, wl = RF["participation_pathway"]["counts"], RF["penalty_type"]["counts"], RF["min_size_kw"], RF["wholesale_linkage"]
para(
    f"The REFLEX industrial fields add terms that matter to large sites but are absent from the source dataset. Of "
    f"{RF['participation_pathway']['n']} programs with a stated enrollment route, {pp.get('direct or aggregator', 0)} accept "
    f"either direct or aggregator enrollment, {pp.get('direct', 0)} are direct-only and {pp.get('aggregator', 0)} are "
    f"aggregator-only. Non-performance consequences are mild: of {RF['penalty_type']['n']} programs stating them, "
    f"{pen.get('forfeit/reduced payment', 0)} reduce or forfeit payment, {pen.get('removal from program', 0)} may remove "
    f"the customer, and only {pen.get('per-kW or per-kWh penalty', 0)} charge an explicit per-kW or per-kWh penalty. Where a "
    f"minimum size is published (n = {msz['n']}), the median is {msz['median']:.0f} kW and {msz['share_le_100kw']}% set it at "
    f"100 kW or less, well within reach of most industrial sites. {wl['linked']} of {wl['n']} programs describe a link to "
    f"an RTO/ISO market or emergency trigger, most often ISO-NE peak targeting or ERCOT/CAISO emergency alerts.")

doc.add_heading("3.2 Data-driven archetypes and what makes C&I designs different (RQ2)", level=2)
f6 = figure("fig6_cluster_heatmap", f"k-means archetypes (k={K['k']}): share of programs in each cluster with each feature; "
            "n/a = not disclosed.", 4.6)
import pandas as pd
prof = {int(c): v for c, v in K["profile"].items()}
memb = pd.read_csv(ROOT / "analysis" / "tables" / "cluster_membership.csv")


def g(c, f):
    v = prof[c].get(f)
    return -1 if v is None else v


# name clusters from their profiles (robust to k and k-means label order)
def _label_clusters(full):
    """Threshold-based archetype labels (robust to k and k-means label order)."""
    L = {"sparse": ("Limited-event programs with sparse incentive disclosure", "Limited-event, sparse disclosure"),
         "storage": ("Storage enablement (upfront payments, direct dispatch)", "Storage enablement"),
         "year": ("Year-round capacity / curtailment commitment (faster dispatch, emergencies)", "Year-round commitment"),
         "seasonal": ("Seasonal pay-for-performance (summer events, longer notice)", "Seasonal pay-for-performance"),
         "other": ("Other / mixed designs", "Other / mixed")}
    out, rest = {}, []
    for c in prof:
        if g(c, "Performance incentive") < 0:
            out[c] = "sparse"
        elif g(c, "Upfront incentive") >= 0.5:
            out[c] = "storage"
        else:
            rest.append(c)
    rest.sort(key=lambda c: g(c, "All-year season") + g(c, "Capacity/retention incentive") - g(c, "Summer-only season"), reverse=True)
    for i, c in enumerate(rest):
        out[c] = "year" if i == 0 and len(rest) > 1 else "seasonal" if i == len(rest) - 1 else "other"
    return {c: L[v][0 if full else 1] for c, v in out.items()}


names = _label_clusters(True)
rows = []
for c in range(K["k"]):
    ex = memb[memb.cluster == c].drop_duplicates("prog_name").head(2)
    rows.append([f"C{c + 1}", names[c], K["sizes"][str(c)], K["dominant_type"][str(c)],
                 "; ".join(ex.pa_name + ": " + ex.prog_name)])
table("Design archetypes identified by k-means clustering", ["Cluster", "Interpretation", "n", "Dominant type", "Examples"], rows,
      [0.55, 2.0, 0.35, 1.0, 2.6])
para(
    f"Clustering yields {K['k']} archetypes (Figure {f6}). The structure is real but modest: the silhouette is "
    f"{K['silhouette'][str(K['k'])]:.2f}, and bootstrap refits reproduce the partition with a median ARI of "
    f"{K['bootstrap_ari_median']}. Two findings stand out. First, archetypes cut across technology types (ARI vs. program "
    f"type = {K['ari_vs_program_type']}): how a program calls and pays for flexibility is a distinct design axis from what "
    f"equipment it targets, which supports organizing a typology around dispatch and payment terms. Second, the "
    f"archetypes map onto program models practitioners describe: "
    + "; ".join(f"{names[c].split(' (')[0].lower()} (C{c + 1}, n = {K['sizes'][str(c)]})" for c in range(K["k"])) + ".")
f5 = figure("fig5_classifier_importance", "Permutation importance of design features for classifying C&I vs. residential "
            "programs (random forest).", 5.6)
tf = CL["top_features"]
para(
    f"A random forest distinguishes C&I from residential programs with ROC AUC {CL['auc_rf_mean']:.2f} "
    f"(SD {CL['auc_rf_sd']:.2f}); a logistic baseline reaches {CL['auc_lr_mean']:.2f}. Design is therefore only partly "
    f"segment-specific: many C&I programs reuse mass-market templates. The most informative features (Figure {f5}) are "
    f"{tf[0]['feature'].split(' (')[0].lower()}, {tf[1]['feature'].lower()} and {tf[2]['feature'].lower()}. C&I programs tend to allow "
    f"shorter notice and shorter events, rely on performance rather than upfront incentives, and run summer-only seasons. "
    f"These are coarse levers for programs aiming at large industrial loads, whose constraints differ sharply from those "
    f"of thermostats.")

doc.add_heading("3.3 A decade of reported industrial DR and the outlook to 2030 (RQ3)", level=2)
f7 = figure("fig7_eia_industrial_mw_forecast", "U.S. industrial DR potential and actual peak savings reported on EIA-861, "
            "with backtested forecasts and 80% intervals.")
pot, act, bal = FC["potential_mw_ind"], FC["actual_mw_ind"], FC["potential_mw_ind_balanced"]
para(
    f"Industrial customers account for {round(100 * E['ind_share_potential_2024'])}% of all reported DR potential peak "
    f"savings in 2024 ({gw(E['potential_mw_ind_2024'])} of industrial potential and {gw(E['actual_mw_ind_2024'])} actually "
    f"delivered at peak), down from {round(100 * TT['ind_share_potential']['first'])}% in 2014. Reported industrial potential "
    f"declined significantly over 2014-2024 (Kendall tau = {TT['potential_mw_ind']['kendall_tau']}, p = "
    f"{TT['potential_mw_ind']['p']}; Theil-Sen slope {TT['potential_mw_ind']['theil_sen_slope_per_yr']:.0f} MW/yr). Part of "
    f"this decline is a reporting artifact: in the balanced panel the decline is smaller and not statistically significant "
    f"(tau = {TT['potential_mw_ind_balanced']['kendall_tau']}, p = {TT['potential_mw_ind_balanced']['p']}). Actual peak "
    f"savings show no significant trend (p = {TT['actual_mw_ind']['p']}).")
f8 = figure("fig8_eia_cost_and_size", "Incentive spending per kW of industrial potential, and potential kW per enrolled "
            "industrial customer.")
para(
    f"Two cost and size indicators move in the opposite direction (Figure {f8}). Industrial incentive spending rose from "
    f"${E['incentives_musd_ind_2014']:.0f} million to ${E['incentives_musd_ind_2024']:.0f} million, so spending per kW of "
    f"potential increased from ${TT['usd_per_kw_potential_ind']['first']:.0f} to ${TT['usd_per_kw_potential_ind']['last']:.0f}/kW-yr "
    f"(tau = {TT['usd_per_kw_potential_ind']['kendall_tau']}, p = {TT['usd_per_kw_potential_ind']['p']}). Enrolled industrial "
    f"customers fell from {E['enrolled_ind_2014']:,} to {E['enrolled_ind_2024']:,} while potential per customer grew from "
    f"{TT['kw_per_customer_ind']['first']:.0f} to {TT['kw_per_customer_ind']['last']:.0f} kW (p = {TT['kw_per_customer_ind']['p']}). "
    f"Programs are paying more per kW to a smaller, larger-load set of participants.")
table("Forecasts for 2030 (best model selected on 2022-2024 holdout)",
      ["Series", "Best model", "2030 forecast", "80% interval"],
      [["Industrial potential peak savings (all reporters)", pot["best"].replace("_", " "), gw(pot["mean"][-1]), f"{gw(pot['lo80'][-1])}-{gw(pot['hi80'][-1])}"],
       ["Industrial potential, balanced panel", bal["best"].replace("_", " "), gw(bal["mean"][-1]), f"{gw(bal['lo80'][-1])}-{gw(bal['hi80'][-1])}"],
       ["Industrial actual peak savings", act["best"].replace("_", " "), gw(act["mean"][-1]), f"{gw(max(act['lo80'][-1], 0))}-{gw(act['hi80'][-1])}"],
       ["Incentive spend per kW of potential", FC["usd_per_kw_potential_ind"]["best"], f"${FC['usd_per_kw_potential_ind']['mean'][-1]:.0f}/kW-yr",
        f"${FC['usd_per_kw_potential_ind']['lo80'][-1]:.0f}-{FC['usd_per_kw_potential_ind']['hi80'][-1]:.0f}"]],
      [2.7, 1.1, 1.1, 1.4])
para(
    f"Statistical forecasts are deliberately conservative: simple models beat trend extrapolation on the holdout, and "
    f"they project reported industrial capability that is flat to slightly declining through 2030 "
    f"({gw(pot['mean'][-1])} potential, 80% interval {gw(pot['lo80'][-1])}-{gw(pot['hi80'][-1])}). These are "
    f"business-as-usual baselines, not predictions of what program redesign or large-load tariffs could achieve. Their "
    f"value is in framing the gap that new designs must close.")
f9 = figure("fig9_eia_regional", "Industrial DR potential by region (EIA-861).")
reg = E["regional_2014_2024_gw"]
para(
    f"Regionally (Figure {f9}), reported industrial DR is concentrated in the Southeast ({reg['Southeast'][1]:.1f} GW) and "
    f"Midwest/Central ({reg['Midwest/Central'][1]:.1f} GW), regions that the LBNL source dataset barely covers and where "
    f"the characteristics database still has fewer programs ({REGU.get('Southeast', 0)} and {REGU.get('Midwest/Central', 0)}) "
    f"than the West. Low values for the Northeast and Texas reflect market structure (industrial DR there flows mainly through "
    f"RTO/ISO and ERCOT programs) rather than a lack of flexibility.")

# ------------------------------------------------------------------ 4 discussion
doc.add_heading("4. Discussion: Implications for the Future of Industrial Programs", level=1)
bullet("Mismatch between where capability is and where design data exist. The regions with the most reported industrial "
       "DR are the least documented. REFLEX coding of manual-curtailment programs and Midwest, Southeast and Texas utilities "
       "narrows the gap, but broader coverage of vertically integrated utilities remains a prerequisite for credible design "
       "guidance.")
bullet("Rising cost per kW is a signal, not just a cost. Higher spending per kW alongside fewer, larger participants "
       "suggests programs are paying more to retain existing large loads. Value-based pricing, such as transparent menus "
       "that price notice, duration and locational value (e.g., Xcel Colorado's generation, transmission and distribution "
       "capacity components), could target spending where flexibility is worth most.")
bullet("Design for industrial operations, not thermostats. The classifier shows C&I programs only partly diverge from "
       "residential templates. Industrial-specific levers include notice/commitment menus, multi-year incentive certainty "
       "(e.g., Connecticut's five-year storage performance rates), production-aware event limits, and aggregator pathways "
       "that lower transaction costs.")
bullet("Large new loads change the baseline. Forecasts based on legacy reporting cannot see flexibility built into new "
       "data centers and advanced manufacturing via large-load tariffs and flexible interconnection. Tracking those "
       "provisions alongside programs is the natural next step.")
bullet(f"Transparency is itself a design feature. {pc(NT['Not specified'])} of programs do not publish notice terms, and "
       f"several large C&I programs publish no payment rate at all. Standardized public program terms would lower search and "
       f"evaluation costs for industrial energy managers.")

doc.add_heading("5. Limitations", level=1)
para(
    "The characteristics database describes published program rules and contains no participation or performance data, "
    "so it cannot identify which designs succeed. It covers utility-administered programs only, not RTO/ISO or "
    "curtailment-service-provider programs. Coverage is uneven by region, and the ConnectedSolutions family still weighs "
    "heavily in the Northeast. REFLEX-added programs and industrial fields were coded with AI assistance from public "
    "documents (some dated or incomplete) and await team verification. Payment normalization requires assumptions (e.g., monthly payments annualized over "
    "the event season). Machine-learning results rest on small samples and should be read as exploratory pattern "
    "detection. EIA-861 data contain reporting discontinuities and exclude most RTO/ISO-direct industrial DR; forecasts are "
    "statistical baselines over a short series.")

doc.add_heading("6. Conclusions and Next Steps", level=1)
para(
    "Utility programs open to industrial customers share a recognizable design vocabulary built around short events, "
    "summer seasons and performance payments, organized into a few archetypes defined by how flexibility is called and "
    "paid for rather than by technology. Reported industrial DR capability has been flat to declining for a decade while "
    "costs per kW rose. Without design change, statistical baselines point to more of the same through 2030. Next steps "
    "are to verify the REFLEX-coded programs, extend coverage of large C&I programs, add participation and evaluation evidence (including EPRI DCFlex "
    "utility input), link programs to rates and large-load tariffs, and update the open dataset and explorer through the "
    "repeatable pipeline.")

doc.add_heading("References", level=1)
refs = [
    "DNV. 2026. MA25DR01-E-C&I - Barriers Study for MA C&I Active Demand Reduction Initiatives. Massachusetts EEAC.",
    "Energy Systems Integration Group (ESIG). 2025. Gaps, Barriers, and Solutions to Demand Response Participation in Wholesale Markets. Reston, VA.",
    "Holecek, B., J. A. Cook, and N. Mims Frick. 2026. Utility Rates for Industrial Load Flexibility: Common Characteristics and Typology. Lawrence Berkeley National Laboratory (REFLEX technical brief).",
    "Johnson, A., A. Fraser, and D. York. 2024. Enabling Industrial Demand Flexibility: Aligning Industrial Consumer and Grid Benefits. ACEEE White Paper.",
    "Lawrence Berkeley National Laboratory. 2026. Demand flexibility program dataset (lbnl_demand_flexibility_program_data_2026). Energy Markets & Planning Department.",
    "Leinauer, C., et al. 2022. Obstacles to demand response: Why industrial companies do not adapt their power consumption to volatile power generation. Energy Policy 165: 112876.",
    "Pedregosa, F., et al. 2011. Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research 12: 2825-2830.",
    "Razdan, S., J. Downing, and L. White. 2025. Pathways to Commercial Liftoff: Virtual Power Plants 2025 Update. U.S. Department of Energy.",
    "Seabold, S., and J. Perktold. 2010. Statsmodels: Econometric and statistical modeling with Python. Proceedings of the 9th Python in Science Conference.",
    "Specian, M., and A. Aquino. 2026. Faster and Cheaper: Demand-Side Solutions for Rapid Load Growth. Washington, DC: ACEEE.",
    "U.S. Energy Information Administration (EIA). 2014-2025. Annual Electric Power Industry Report, Form EIA-861 detailed data files, 2013-2024.",
]
for r_ in refs:
    p = para(r_, size=10, space_after=3)
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.first_line_indent = Inches(-0.3)

out = ROOT / "paper" / "REFLEX_ACEEE2027_industrial_programs_DRAFT.docx"
doc.save(out)
print("Wrote", out.relative_to(ROOT), "| figures:", fig_no[0], "tables:", tab_no[0])
