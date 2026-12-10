"""Build the results summary deck (PowerPoint) on the REFLEX Task 2.6 slide master.

Numbers are read from analysis/results.json; figures from analysis/figures.
Run from the repository root:  python3 deck/build_deck.py [path/to/template.pptx]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "deck" / "template" / "reflex_task26_master.pptx"
R = json.loads((ROOT / "analysis" / "results.json").read_text())
FIG = ROOT / "analysis" / "figures"
ASSETS = ROOT / "deck" / "assets"
D, E, C, K, P, CL, NT = (R[k] for k in ("dataset", "eia", "characteristics", "clusters", "price_of_speed", "classifier", "notice_tiers"))
TT, FC = E["trend_tests_2014_2024"], E["forecasts"]
N = D["industrial_unique_programs"]
RF, SRC, REGU = R["reflex_fields"], D["industrial_unique_by_source"], D["industrial_unique_by_region"]
INK, MUTED = RGBColor(0x19, 0x19, 0x19), RGBColor(0x66, 0x66, 0x66)

prs = Presentation(str(TEMPLATE))
# drop the template's existing slides, keep its masters/layouts
sldIdLst = prs.slides._sldIdLst
for sldId in list(sldIdLst):
    prs.part.drop_rel(sldId.rId)
    sldIdLst.remove(sldId)
L_TITLE, L_OBJ, L_SECTION = prs.slide_layouts[0], prs.slide_layouts[2], prs.slide_layouts[3]
W, H = prs.slide_width, prs.slide_height


def gw(mw):
    return f"{mw / 1000:.1f} GW"


def pc(n, d=N):
    return f"{round(100 * n / d)}%"


def remove_body(slide):
    for ph in list(slide.placeholders):
        if ph.placeholder_format.idx == 1:
            ph._element.getparent().remove(ph._element)


def title_only(title):
    s = prs.slides.add_slide(L_OBJ)
    s.shapes.title.text = title
    for p in s.shapes.title.text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(26)
    remove_body(s)
    return s


def bullets(slide, items, left, top, width, height, size=16):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        level = 1 if it.startswith("  ") else 0
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = ("• " if level == 0 else "– ") + it.strip()
        p.level = level
        p.space_after = Pt(6)
        for r in p.runs:
            r.font.size = Pt(size - 2 * level)
            r.font.color.rgb = INK if level == 0 else MUTED
    return tb


def note(slide, text, top=Emu(6300000)):
    tb = slide.shapes.add_textbox(Inches(0.52), top, Inches(8.6), Inches(0.4))
    tb.text_frame.word_wrap = True
    p = tb.text_frame.paragraphs[0]
    p.text = text
    p.runs[0].font.size = Pt(10)
    p.runs[0].font.color.rgb = MUTED


def picture(slide, name, left, top, width=None, height=None, folder=FIG):
    return slide.shapes.add_picture(str(folder / name), left, top, width=width, height=height)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


TOP = Inches(1.55)

# 1 title
s = prs.slides.add_slide(L_TITLE)
s.shapes.title.text = "Industrial Load Flexibility Programs:\nDataset, Explorer, and Outlook to 2030"
for p in s.shapes.title.text_frame.paragraphs:
    for r in p.runs:
        r.font.size = Pt(38)
s.placeholders[1].text = ("Task 2.6: Utility Programs & Rates | Supports Milestone 2.2.4\n"
                          "DRAFT results summary for team review | [Presenters to confirm]")
for p in s.placeholders[1].text_frame.paragraphs:
    for r in p.runs:
        r.font.size = Pt(18)

# 2 key findings
s = title_only("Key findings")
bullets(s, [
    f"Built a repeatable pipeline: {D['records_total']} program records; {N} unique industrial-relevant programs coded "
    f"across {D['industrial_states']} states ({SRC.get('LBNL', 0)} LBNL + {SRC.get('REFLEX-added', 0)} added by REFLEX, "
    f"incl. manual-curtailment programs the LBNL technology screen excludes)",
    f"Programs share a common design vocabulary: 3-4 hr events, summer seasons, performance pay "
    f"({pc(C['Performance payment'])}); {pc(NT['None / real-time'] + NT['Under 1 hour'])} dispatch with <1 hr notice; "
    f"{pc(NT['Not specified'])} publish no notice terms",
    f"ML finds {K['k']} design archetypes that cut across technology types (ARI vs. type = {K['ari_vs_program_type']}). "
    f"Program design is about how flexibility is called and paid for, not the equipment",
    f"EIA-861: industrial = {round(100 * E['ind_share_potential_2024'])}% of reported DR potential "
    f"({gw(E['potential_mw_ind_2024'])}); flat-to-declining since 2014 while incentive $/kW rose "
    f"${TT['usd_per_kw_potential_ind']['first']:.0f} → ${TT['usd_per_kw_potential_ind']['last']:.0f}/kW-yr",
    f"Business-as-usual forecast to 2030: {gw(FC['potential_mw_ind']['mean'][-1])} potential "
    f"(80% band {gw(FC['potential_mw_ind']['lo80'][-1])}-{gw(FC['potential_mw_ind']['hi80'][-1])}). New designs are needed to grow it",
    "Target venue: 2027 ACEEE Summer Study on Energy Efficiency in Industry. Proposal due Jan 22, 2027",
], Inches(0.6), TOP, Inches(11.1), Inches(4.6), size=17)

# 3 pipeline
s = title_only("A repeatable dataset pipeline")
steps = [("1  Ingest", "LBNL program dataset\n(71 coded fields)\n+ REFLEX C&I screening\n+ additional programs list"),
         ("2  Match & de-duplicate", "state + utility tokens\n+ fuzzy program name\n→ QA report for review"),
         ("3  Team coding file", "manual_coding.csv\nnever overwritten;\nvalues override source"),
         ("4  Derive & validate", "region, notice minutes/tier,\nincentive components,\n$/kW-yr normalization"),
         ("5  Publish", "programs.csv / .json\ncoding queue · QA report\nexplorer · EIA-861 panel")]
bw, gap = Inches(2.1), Inches(0.16)
for i, (h, b) in enumerate(steps):
    left = Inches(0.55) + i * (bw + gap)
    box = s.shapes.add_shape(1, left, Inches(1.8), bw, Inches(2.3))
    box.fill.solid(); box.fill.fore_color.rgb = RGBColor(0xEE, 0xF4, 0xFC)
    box.line.color.rgb = RGBColor(0x25, 0x7D, 0xE0); box.line.width = Pt(1.25)
    tf = box.text_frame; tf.word_wrap = True
    tf.paragraphs[0].text = h
    tf.paragraphs[0].runs[0].font.bold = True; tf.paragraphs[0].runs[0].font.size = Pt(14)
    tf.paragraphs[0].runs[0].font.color.rgb = INK
    p = tf.add_paragraph(); p.text = b
    p.runs[0].font.size = Pt(11.5); p.runs[0].font.color.rgb = MUTED
bullets(s, [
    "One command rebuilds everything: make all  (data → analysis → site → paper → deck)",
    "Re-running with a new LBNL release or new screening rows appends new candidates to the coding queue; team codes persist",
    f"Current build: {D['records_coded']} coded / {D['records_to_code']} awaiting coding / {D['excluded']} excluded; "
    f"exports reflex_industrial_program_data_2026.xlsx (augmented LBNL workbook)",
], Inches(0.6), Inches(4.45), Inches(11.1), Inches(1.6), size=15)

# 4 explorer
s = title_only("Program Explorer: searchable map + table for GitHub Pages")
if (ASSETS / "explorer.png").exists():
    picture(s, "explorer.png", Inches(0.5), Inches(1.45), height=Inches(4.75), folder=ASSETS)
bullets(s, [
    "Static site in /docs: no server, no API keys, works offline",
    "Search + filters (region, type, notice, coding status)",
    "State choropleth; click to filter; hover tooltips",
    "Row details: source links + REFLEX industrial fields; CSV and .xlsx download",
    "Light/dark themes; rebuilt by the pipeline",
], Inches(8.05), Inches(1.6), Inches(3.9), Inches(4.5), size=14)
notes(s, "Publish by pushing the repo to GitHub and enabling Pages from the /docs folder (Settings → Pages).")

# 5 coverage
s = title_only("Coverage: REFLEX coding fills the Midwest and Texas gaps, but the West still dominates")
picture(s, "fig1_type_by_region.png", Inches(0.6), TOP, width=Inches(7.6))
bullets(s, [
    f"LBNL source: 0 Midwest and 2 Texas industrial programs; now {REGU.get('Midwest/Central', 0)} and {REGU.get('Texas', 0)} unique programs",
    f"Added {SRC.get('REFLEX-added', 0)} programs incl. {D['technology_not_required']} manual-curtailment programs the LBNL technology screen excluded",
    f"West {REGU.get('West', 0)} / Northeast {REGU.get('Northeast/Mid-Atlantic', 0)} vs Southeast {REGU.get('Southeast', 0)}: EIA shows the most industrial DR in the Southeast and Midwest",
], Inches(8.4), Inches(1.8), Inches(3.5), Inches(4.2), size=14)

# 6 characteristics
s = title_only(f"How industrial-relevant programs are designed (N={N})")
picture(s, "fig3_characteristics.png", Inches(0.5), TOP, width=Inches(7.3))
ev = R["events"]
bullets(s, [
    f"Performance pay is the norm ({pc(C['Performance payment'])}); capacity pay {pc(C['Capacity / reservation payment'])}; upfront {pc(C['Upfront / enablement payment'])} (storage)",
    f"{ev['event_hours_3to4_share']}% cap events at 3-4 hrs; annual event limits range {ev['event_count_min']:.0f}-{ev['event_count_max']:.0f}",
    f"{pc(C['Requires a specific rate/tariff'])} require a specific rate: programs and rates are coupled",
], Inches(8.0), Inches(1.8), Inches(3.9), Inches(4.2), size=14)

# 7 notice & price of speed
s = title_only("Notice terms vary widely; speed is priced within utilities but not across them")
picture(s, "fig2_notice_tiers.png", Inches(0.4), TOP, width=Inches(5.7))
picture(s, "fig4_price_of_speed.png", Inches(6.25), TOP, width=Inches(5.6))
note(s, f"Across programs: Spearman ρ = {P['spearman_rho']} (p = {P['spearman_p']}, n = {P['n']}); median ${P['median_usd_kw_yr_under_1hr']:.0f} vs "
        f"${P['median_usd_kw_yr_1hr_plus']:.0f}/kW-yr for <1 hr vs slower. Within Pacific Power's menu: $30 / $75 / $85 per kW-yr for 60-min / 7-min / real-time.",
     top=Inches(4.75))

# 7b REFLEX industrial fields
s = title_only("Industrial terms REFLEX added: enrollment, penalties, size, market links")
pp, pen, msz, wl = RF["participation_pathway"]["counts"], RF["penalty_type"]["counts"], RF["min_size_kw"], RF["wholesale_linkage"]
bullets(s, [
    f"Enrollment route (n = {RF['participation_pathway']['n']}): {pp.get('direct or aggregator', 0)} direct or aggregator · "
    f"{pp.get('direct', 0)} direct only · {pp.get('aggregator', 0)} aggregator only",
    f"Non-performance (n = {RF['penalty_type']['n']}): {pen.get('forfeit/reduced payment', 0)} reduce/forfeit payment · "
    f"{pen.get('removal from program', 0)} may remove customer · only {pen.get('per-kW or per-kWh penalty', 0)} charge explicit penalties",
    f"Minimum size (n = {msz['n']}): median {msz['median']:.0f} kW; {msz['share_le_100kw']}% at ≤100 kW, so accessible to most industrial sites",
    f"Contract term stated for {RF['contract_term_months']['n']} programs (median {RF['contract_term_months']['median']:.0f} months)",
    f"{wl['linked']} of {wl['n']} programs reference an RTO/ISO market or emergency trigger (ISO-NE peak, ERCOT/CAISO EEA)",
    "Coded from utility pages, tariffs and manuals with AI assistance; pending team verification",
], Inches(0.6), TOP, Inches(11.1), Inches(4.7), size=16)

# 8 archetypes
s = title_only(f"Machine learning: {K['k']} data-driven program archetypes")
picture(s, "fig6_cluster_heatmap.png", Inches(0.45), Inches(1.5), width=Inches(6.6))
prof = {int(c): v for c, v in K["profile"].items()}


def g(c, f):
    v = prof[c].get(f)
    return -1 if v is None else v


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


names = _label_clusters(False)
bullets(s, [f"C{c + 1} ({K['sizes'][str(c)]}): {names[c]}" for c in range(K["k"])] + [
    f"Silhouette {K['silhouette'][str(K['k'])]:.2f} (modest); bootstrap ARI {K['bootstrap_ari_median']} (stable)",
    f"ARI vs. program type = {K['ari_vs_program_type']}: archetypes cut across technologies",
], Inches(7.3), Inches(1.7), Inches(4.65), Inches(4.5), size=13)

# 9 classifier
s = title_only("Machine learning: C&I designs only partly diverge from residential templates")
picture(s, "fig5_classifier_importance.png", Inches(0.5), TOP, width=Inches(7.4))
bullets(s, [
    f"Random forest ROC AUC {CL['auc_rf_mean']:.2f} ± {CL['auc_rf_sd']:.2f} (logistic {CL['auc_lr_mean']:.2f}); n = {CL['n']}",
    "C&I: shorter notice and events, performance pay, summer-only",
    "Implication: room for industrial-specific designs (notice menus, production-aware limits, multi-year certainty)",
], Inches(8.1), Inches(1.8), Inches(3.8), Inches(4.2), size=14)

# 10 EIA trend & forecast
s = title_only("A decade of reported industrial DR, and a business-as-usual outlook")
picture(s, "fig7_eia_industrial_mw_forecast.png", Inches(0.45), TOP, width=Inches(8.0))
pot, bal = FC["potential_mw_ind"], FC["potential_mw_ind_balanced"]
bullets(s, [
    f"Potential: {gw(TT['potential_mw_ind']['first'])} → {gw(TT['potential_mw_ind']['last'])} (τ = {TT['potential_mw_ind']['kendall_tau']}, p = {TT['potential_mw_ind']['p']})",
    f"Balanced panel ({E['balanced_panel_utility_states']} utility-states): decline not significant (p = {TT['potential_mw_ind_balanced']['p']})",
    f"2030: {gw(pot['mean'][-1])} [{gw(pot['lo80'][-1])}-{gw(pot['hi80'][-1])}]",
    "Model chosen by 3-yr holdout backtest",
], Inches(8.6), Inches(1.75), Inches(3.4), Inches(4.4), size=13)
note(s, "SCE reported 3,051 MW (2014) vs 166 MW (2016) of industrial potential; PG&E absent after 2016. RTO/ISO-direct industrial DR is largely not in utility EIA-861 data.")

# 11 cost and size
s = title_only("Paying more per kW to fewer, larger industrial participants")
picture(s, "fig8_eia_cost_and_size.png", Inches(0.5), TOP, width=Inches(8.2))
bullets(s, [
    f"Industrial incentives ${E['incentives_musd_ind_2014']:.0f}M → ${E['incentives_musd_ind_2024']:.0f}M",
    f"$/kW of potential: ${TT['usd_per_kw_potential_ind']['first']:.0f} → ${TT['usd_per_kw_potential_ind']['last']:.0f} (p = {TT['usd_per_kw_potential_ind']['p']})",
    f"Enrolled customers {E['enrolled_ind_2014']:,} → {E['enrolled_ind_2024']:,}; kW per customer {TT['kw_per_customer_ind']['first']:.0f} → {TT['kw_per_customer_ind']['last']:.0f}",
], Inches(8.85), Inches(1.8), Inches(3.1), Inches(4.2), size=13)

# 12 regional
s = title_only("Regional context for the 2-pagers")
picture(s, "fig9_eia_regional.png", Inches(0.45), TOP, width=Inches(7.8))
reg = E["regional_2014_2024_gw"]
bullets(s, [
    f"Southeast {reg['Southeast'][1]:.1f} GW and Midwest {reg['Midwest/Central'][1]:.1f} GW lead reported industrial DR",
    "Northeast/Texas low in utility data: DR flows through RTO/ISO and ERCOT programs",
    "West decline is a reporting artifact (SCE/PG&E)",
], Inches(8.45), Inches(1.8), Inches(3.5), Inches(4.2), size=14)

# 13 implications
s = title_only("Implications for the program typology and future designs")
bullets(s, [
    "Organize the typology around dispatch and payment terms (the archetypes), with technology as a secondary attribute",
    "Price the value of flexibility transparently: notice, duration and locational value (e.g., Xcel CO's G/T/D capacity components)",
    "Design for industrial operations: notice/commitment menus, production-aware event caps, multi-year incentive certainty, aggregator pathways",
    "Keep closing the documentation gap where capability is largest (Southeast, Midwest) and in large C&I curtailment programs",
    "Track flexibility in large-load tariffs and flexible interconnection; legacy reporting cannot see it",
    f"Transparency is a design feature: {pc(NT['Not specified'])} of programs publish no notice terms; several publish no payment rate",
], Inches(0.6), TOP, Inches(11.1), Inches(4.7), size=16)

# 14 conference plan
s = title_only("Dissemination plan: 2027 ACEEE Summer Study on Energy Efficiency in Industry")
bullets(s, [
    "July 20-22, 2027 · Niagara Falls, NY",
    "Call for presentation proposals open: 250-word proposal due January 22, 2027; notification April 9, 2027",
    "Recommended track: 4, Energy System Transitions (load growth, reliability, data centers); alternate: 1, Site Energy Management",
    "In-person presentation required; proposal draft and full working paper prepared (repo /paper)",
    "Full-paper outlets to consider afterwards: LBNL/REFLEX report series or a journal (e.g., The Electricity Journal, Energy Policy)",
    "Note: IEEE PES General Meeting 2027 paper deadline (Nov 13, 2026) has passed",
], Inches(0.6), TOP, Inches(11.1), Inches(4.7), size=16)

# 15 limitations & next steps
s = title_only("Limitations and next steps")
bullets(s, [
    "Limitations",
    "  Program rules only: no participation or performance data, so the data cannot say which designs succeed",
    "  Utility programs only (no RTO/ISO or CSP programs); uneven regional coverage; ConnectedSolutions weighs heavily",
    "  REFLEX-added programs and industrial fields are AI-assisted coding from public documents, pending verification",
    "  Small samples for ML (exploratory); EIA reporting breaks; forecasts are statistical baselines",
    "Next steps",
    "  Team verification of REFLEX-coded records; add CPS Energy Large Commercial DR and Pacific Power OR record; refresh dated sources",
    "  Add evaluation and EPRI DCFlex evidence on program outcomes; link programs ↔ rates ↔ large-load tariffs",
    "  Team review of the paper draft → submit ACEEE proposal by Jan 22, 2027; publish explorer on GitHub Pages",
], Inches(0.6), TOP, Inches(11.1), Inches(4.8), size=16)

out = ROOT / "deck" / "REFLEX_Task2.6_programs_results_DRAFT.pptx"
prs.save(out)
print("Wrote", out.relative_to(ROOT), "| slides:", len(prs.slides))
