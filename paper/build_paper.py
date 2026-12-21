"""Build the Rates & Programs inventory paper from analysis/results.json."""
from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "analysis" / "results.json").read_text())
FIG = ROOT / "analysis" / "figures"
D, E = R["dataset"], R["eia"]
N = D["entries_total"]

doc = Document()
normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(11)
for style in ("Heading 1", "Heading 2"):
    doc.styles[style].font.name = "Times New Roman"
    doc.styles[style].font.color.rgb = RGBColor(0, 0, 0)
doc.styles["Heading 1"].font.size = Pt(13)
doc.styles["Heading 2"].font.size = Pt(11.5)
for section in doc.sections:
    section.left_margin = section.right_margin = Inches(1)
    section.top_margin = section.bottom_margin = Inches(1)

figure_number = 0
table_number = 0


def para(text, bold=False, italic=False, align=None, size=None, space_after=6):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold, run.italic = bold, italic
    if size:
        run.font.size = Pt(size)
    if align:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    return p


def bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    p.add_run(text)
    p.paragraph_format.space_after = Pt(2)


def figure(name, caption, width=6.1):
    global figure_number
    figure_number += 1
    doc.add_picture(str(FIG / f"{name}.png"), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    para(f"Figure {figure_number}. {caption}", italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=9.5, space_after=9)


def table(caption, header, rows, widths=None):
    global table_number
    table_number += 1
    para(f"Table {table_number}. {caption}", bold=True, size=9.5, space_after=3)
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Light Grid Accent 1"
    for i, label in enumerate(header):
        t.rows[0].cells[i].text = label
    for row in rows:
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
    for row in t.rows:
        for i, cell in enumerate(row.cells):
            if widths:
                cell.width = Inches(widths[i])
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(9)


def pct(value, denominator=N):
    return f"{100 * value / denominator:.1f}%" if denominator else "0%"


def gw(mw):
    return f"{mw / 1000:.1f} GW"


# ---------------------------------------------------------------- front matter
para("DRAFT for internal review: REFLEX Task 2.6", italic=True, size=9)
para("Mapping Utility Rates and Programs for Industrial Load Flexibility: A 632-Entry Inventory and EIA-861 Context",
     bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=15, space_after=5)
para("[Author names and affiliations to be confirmed: REFLEX Task 2.6 team, Lawrence Berkeley National Laboratory]",
     italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=10, space_after=12)

doc.add_heading("Abstract", level=1)
para(
    f"Utility rates, riders, and demand flexibility programs shape how commercial and industrial customers can shift or "
    f"curtail electricity use, yet their public terms are spread across several inventories. We combine the LBNL Rates and "
    f"Programs Database with industrial-relevant records from the LBNL demand flexibility dataset and the FEMP Utility "
    f"Program Navigator. The resulting inventory contains {N} entries: {D['entries_by_source']['Base']} base records, "
    f"{D['entries_by_source']['LBNL']} LBNL program records, and {D['entries_by_source']['FEMP']} FEMP records. "
    f"It covers {D['states_total']} states plus DC ({D['jurisdictions_total']} jurisdictions) and "
    f"{D['unique_utilities_and_administrators']} utilities or administrators. "
    f"The file contains {D['program_related_entries']} program or program-rider entries and {D['rate_related_entries']} "
    f"rate or rate-rider entries, so it should not be interpreted as 632 distinct demand-response programs. Time-of-use "
    f"and interruptible or curtailable categories are the most frequent. Dispatchability is recorded for all entries, "
    f"while detail fields such as notice and incentive amounts appear only for a subset and may be inapplicable to some "
    f"entry types. We describe source composition, geographic coverage, category mix, dispatchability, and field coverage. "
    f"A separate EIA-861 panel provides national context on reported industrial demand response from {E['years'][0]} to "
    f"{E['years'][1]}; it is not linked record-by-record to this inventory. The interactive map and downloadable data "
    f"provide a reusable starting point for reviewing utility offerings and their published terms.", size=10.5)

doc.add_heading("1. Introduction", level=1)
para(
    "Industrial load flexibility can be delivered through several retail instruments: time-varying rates, interruptible "
    "tariffs, riders, and separately administered demand-response programs. These offerings often appear in different "
    "catalogs and use different labels, making it difficult for researchers and energy managers to identify what is "
    "available in a state or compare the terms published by utilities. REFLEX Task 2.6 assembled a merged inventory and "
    "an interactive state map to make these records easier to search.")
para(
    "This paper documents the composition and limits of the merged inventory. It asks: (1) what entry types and source "
    "datasets make up the inventory; (2) how do categories and geographic coverage vary; and (3) which fields are "
    "commonly available for comparing offerings? We use descriptive counts and keep rate entries distinct from "
    "program entries throughout. A separate EIA-861 series is included as context on reported industrial DR, not as an "
    "outcome linked to the entries in the inventory.")

doc.add_heading("2. Data and methods", level=1)
doc.add_heading("2.1 Merged rates and programs inventory", level=2)
para(
    f"The December 18, 2026 build contains {N} entries. It begins with the LBNL Rates and Programs Database, adds "
    f"industrial-relevant commercial and industrial program records from the LBNL demand flexibility dataset, and "
    f"adds demand-response and time-variable-pricing records from the FEMP Utility Program Navigator. Residential and "
    f"other out-of-scope records are screened from the additions. Candidate records are matched by state, utility, "
    f"program or rate name, and rate codes where available. The current source mix is {D['entries_by_source']['Base']} "
    f"base entries, {D['entries_by_source']['LBNL']} LBNL additions, and {D['entries_by_source']['FEMP']} FEMP additions.")
para(
    f"Entries are retained at the row level used by the merged workbook. Of the {N} rows, "
    f"{D['entries_by_entry_type']['Rate']} are rates, {D['entries_by_entry_type']['Rider - Rate']} are rate riders, "
    f"{D['entries_by_entry_type']['Program']} are programs, and {D['entries_by_entry_type']['Rider - Program']} "
    f"are program riders. Thus {D['program_related_entries']} rows are program-related and "
    f"{D['rate_related_entries']} are rate-related. A row that covers multiple states counts once in the national "
    f"total and in each state in the map. There are {D['multi_state_entries']} multi-state rows and "
    f"{D['state_entry_mentions']} state-entry mentions across {D['jurisdictions_total']} jurisdictions.")
para(
    "The FEMP source does not provide a consistent customer-class field. Eligibility is therefore screened from its "
    "descriptions; entries whose customer class is not stated are retained with a review flag. The merged workbook "
    "also retains source descriptions and links where available. The current merge log flags 34 added rows as possible "
    "duplicates for team review.")

doc.add_heading("2.2 Descriptive measures", level=2)
bullet("Source and entry-type counts use the 632 inventory rows as the denominator.")
bullet("Geographic coverage counts a multi-state entry in every listed state; state totals therefore exceed the row total.")
bullet("Category counts are multi-label: an entry may appear in more than one category.")
bullet("Field coverage is the number of rows with a recorded value. A blank may mean not applicable or not reported; it is not automatically treated as missing data.")

doc.add_heading("2.3 EIA-861 context series", level=2)
para(
    f"A separate utility-by-state panel summarizes EIA Form 861 demand-response enrollment, potential and actual peak "
    f"savings, and incentive spending for {E['years'][0]}–{E['years'][1]}. Trend tests and forecasts use 2014–2024 "
    f"because 2013 industrial enrollment is an outlier. We also calculate a balanced panel of "
    f"{E['balanced_panel_utility_states']} utility-state pairs reporting industrial potential in every year. This panel "
    f"is contextual and is not matched to the 632 rates and programs entries.")

doc.add_heading("3. Results", level=1)
doc.add_heading("3.1 Source and entry composition", level=2)
figure("fig1_source_entry_type", "Source composition by rate, rate-rider, program, and program-rider entry type.")
source_rows = []
for source in ["Base", "LBNL", "FEMP"]:
    source_rows.append([source, D["entries_by_source"][source]] +
                       [D["source_by_entry_type"][source][kind] for kind in ["Rate", "Rider - Rate", "Program", "Rider - Program"]])
table("Entries by source and type", ["Source", "Total", "Rate", "Rate rider", "Program", "Program rider"],
      source_rows, [1.2, 0.65, 0.7, 0.9, 0.8, 0.9])
para(
    f"Rates and rate riders account for {D['rate_related_entries']} rows ({pct(D['rate_related_entries'])}); "
    f"programs and program riders account for {D['program_related_entries']} ({pct(D['program_related_entries'])}). "
    f"LBNL additions are program records by construction, while the base and FEMP sources include both rate and "
    f"program entries. The total therefore describes a mixed inventory, rather than a count of unique DR programs.")

doc.add_heading("3.2 Geographic coverage and categories", level=2)
figure("fig2_state_coverage", "The 18 states with the most listed entries. Multi-state entries count once in each state.", 5.8)
figure("fig3_category_incidence", "Category incidences; entries with multiple categories appear more than once.", 5.8)
top_state, top_state_count = next(iter(D["entries_by_state"].items()))
top_category, top_category_count = next(iter(D["category_incidence"].items()))
second_category = list(D["category_incidence"].items())[1]
para(
    f"The inventory has entries in {D['states_total']} states plus DC; Alaska has no listed entry. "
    f"Counting each multi-state row in every jurisdiction "
    f"produces {D['state_entry_mentions']} state-entry mentions. {top_state} has the largest count "
    f"({top_state_count}); California, Florida, and New York are among the most represented states. At the five-region "
    f"level, the largest totals are {D['entries_by_region']['Midwest/Central']} in the Midwest/Central, "
    f"{D['entries_by_region']['West']} in the West, and {D['entries_by_region']['Southeast']} in the Southeast.")
para(
    f"Time-of-use is the most frequent category ({top_category_count} entries), followed by "
    f"{second_category[0]} ({second_category[1]}). These counts overlap because some entries have more than one "
    f"category. They describe how the inventory is coded, not the prevalence of these offerings across all utilities "
    f"or customers.")

doc.add_heading("3.3 Dispatchability and published detail", level=2)
figure("fig4_dispatchability", "Dispatchability classification by entry type; within-type percentages.", 5.8)
figure("fig5_field_coverage", "Rows with a value recorded in selected terms fields. Blank values may be not applicable or not reported.", 5.8)
dispatch_capable = D["dispatchability"]["Dispatchable"] + D["dispatchability"]["Both"]
para(
    f"The database codes {D['dispatchability']['Dispatchable']} entries as dispatchable and "
    f"{D['dispatchability']['Both']} as offering both dispatchable and non-dispatchable features; "
    f"{D['dispatchability']['Non-Dispatchable']} are non-dispatchable and {D['dispatchability']['Other']} have another "
    f"classification. Dispatchability varies by entry type: most program and program-rider rows are classified as "
    f"dispatchable, while most rate rows are non-dispatchable. This is consistent with rates and programs describing "
    f"different operating mechanisms.")
para(
    f"A source link is recorded for {D['field_record_counts']['Source link']} entries. Minimum-demand terms appear in "
    f"{D['field_record_counts']['Minimum demand']} entries, notice in {D['field_record_counts']['Curtailment notice']}, "
    f"and incentive amounts in {D['field_record_counts']['Incentive amount']}. These latter fields often do not apply "
    f"to ordinary tariff entries, so their row counts should not be read as missingness rates without first defining "
    f"the relevant entry-type denominator. {D['eligibility_review_entries']} screened entries carry an eligibility "
    f"review flag.")

doc.add_heading("3.4 EIA-861 industrial DR context", level=2)
figure("fig7_eia_industrial_mw_forecast", "Reported industrial potential and actual peak savings, with statistical context through 2030.", 6.1)
figure("fig8_eia_cost_and_size", "Reported incentive spending per kW of industrial potential and potential kW per enrolled customer.", 6.1)
figure("fig9_eia_regional", "Reported industrial demand-response potential by region.", 6.1)
trend = E["trend_tests_2014_2024"]
para(
    f"EIA-861 reports {gw(E['potential_mw_ind_2024'])} of industrial DR potential and "
    f"{gw(E['actual_mw_ind_2024'])} of actual peak savings in 2024. Industrial potential changed from "
    f"{gw(trend['potential_mw_ind']['first'])} in 2014 to {gw(trend['potential_mw_ind']['last'])} in 2024; "
    f"the trend test gives Kendall tau {trend['potential_mw_ind']['kendall_tau']} (p={trend['potential_mw_ind']['p']}). "
    f"Reporting changes affect interpretation: Southern California Edison reports "
    f"{E['sce_potential_mw_ind'].get('2014', 0):,.0f} MW in 2014 and "
    f"{E['sce_potential_mw_ind'].get('2016', 0):,.0f} MW in 2016, while much RTO/ISO-direct activity is outside the "
    f"utility reporting series. These EIA statistics provide market context and do not measure the performance of "
    f"individual entries in the merged inventory.")

doc.add_heading("4. Discussion", level=1)
para(
    "The merged inventory brings rate schedules, riders, and programs into one searchable file, but the unit of "
    "analysis is an entry rather than a unique customer offering. State-specific tariffs can have similar names, and "
    "multi-state entries appear in several state counts. Users should inspect entry type and source before combining "
    "records or interpreting a state total as a count of distinct programs.")
para(
    "The mixed inventory also shows why a single disclosure score is not appropriate across all entries. Notice, event "
    "limits, and incentive amounts are central for dispatchable programs but are generally not applicable to ordinary "
    "time-of-use rates. A next iteration could report field coverage separately within rate, rider, and program groups, "
    "and could validate source-specific customer eligibility against current utility tariffs.")

doc.add_heading("5. Limitations and conclusion", level=1)
para(
    "This database is a compiled inventory, not a probability sample of U.S. utilities or a census of every offering. "
    "It inherits differences in source coverage and coding. FEMP customer class is inferred from descriptions, some "
    "entries remain flagged for eligibility review, and 34 added rows carry a possible-duplicate flag. Published terms "
    "can change; users should verify them with the utility. The EIA-861 panel has reporting discontinuities and omits "
    "much activity enrolled directly through RTO/ISO markets. No record-level linkage is claimed between the two data "
    "sources.")
para(
    f"The current release contains {N} rates and program entries across {D['states_total']} states plus DC. Its value is to make "
    "a diverse set of utility offerings searchable and inspectable, with source links and a transparent record-level "
    "breakdown. Future updates should review flagged duplicates and eligibility, improve field coverage within relevant "
    "entry types, and preserve the distinction between rates and programs in both the data and its summaries.")

doc.add_heading("Data availability", level=1)
para("The merged workbook, CSV, JSON, source files, and build scripts are maintained in the REFLEX Utility Programs repository. "
     "The public explorer provides state filters, record details, links, and a filtered CSV download.")

out = ROOT / "paper" / "REFLEX_ACEEE2027_rates_programs_inventory_DRAFT.docx"
doc.save(out)
print(f"Wrote {out}")
