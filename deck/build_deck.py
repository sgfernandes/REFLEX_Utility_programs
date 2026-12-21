"""Build a summary deck for the 632-entry Rates & Programs Database."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "deck" / "template" / "reflex_task26_master.pptx"
R = json.loads((ROOT / "analysis" / "results.json").read_text())
D, E = R["dataset"], R["eia"]
FIG = ROOT / "analysis" / "figures"
INK, MUTED = RGBColor(0x19, 0x19, 0x19), RGBColor(0x66, 0x66, 0x66)

prs = Presentation(str(TEMPLATE))
slide_ids = prs.slides._sldIdLst
for slide_id in list(slide_ids):
    prs.part.drop_rel(slide_id.rId)
    slide_ids.remove(slide_id)
TITLE_LAYOUT, BODY_LAYOUT = prs.slide_layouts[0], prs.slide_layouts[2]


def title_slide(title, subtitle):
    slide = prs.slides.add_slide(TITLE_LAYOUT)
    slide.shapes.title.text = title
    for paragraph in slide.shapes.title.text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.size = Pt(34)
    slide.placeholders[1].text = subtitle
    for paragraph in slide.placeholders[1].text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.size = Pt(17)
    return slide


def slide_with_title(title):
    slide = prs.slides.add_slide(BODY_LAYOUT)
    slide.shapes.title.text = title
    for paragraph in slide.shapes.title.text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.size = Pt(25)
    for placeholder in list(slide.placeholders):
        if placeholder.placeholder_format.idx == 1:
            placeholder._element.getparent().remove(placeholder._element)
    return slide


def bullets(slide, items, left, top, width, height, size=15):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    for i, item in enumerate(items):
        paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        paragraph.text = "• " + item
        paragraph.space_after = Pt(8)
        for run in paragraph.runs:
            run.font.size = Pt(size)
            run.font.color.rgb = INK
    return box


def picture(slide, name, left, top, width=None, height=None):
    return slide.shapes.add_picture(str(FIG / name), left, top, width=width, height=height)


def note(slide, text, left=Inches(0.6), top=Inches(6.75), width=Inches(11.7)):
    box = slide.shapes.add_textbox(left, top, width, Inches(0.35))
    paragraph = box.text_frame.paragraphs[0]
    paragraph.text = text
    for run in paragraph.runs:
        run.font.size = Pt(9)
        run.font.color.rgb = MUTED


# 1. Title
title_slide(
    "Utility Rates & Programs for Industrial Load Flexibility",
    "REFLEX Task 2.6 | 632-entry inventory, interactive map, and EIA-861 context | DRAFT for team review",
)

# 2. Scope and composition
slide = slide_with_title("A 632-entry inventory, with rates kept distinct from programs")
bullets(slide, [
    f"{D['entries_total']} total entries: {D['entries_by_source']['Base']} base, {D['entries_by_source']['LBNL']} LBNL, and {D['entries_by_source']['FEMP']} FEMP",
    f"{D['program_related_entries']} program or program-rider entries; {D['rate_related_entries']} rate or rate-rider entries",
    f"{D['states_total']} states plus DC ({D['jurisdictions_total']} jurisdictions); {D['unique_utilities_and_administrators']} utilities or administrators",
    f"{D['state_entry_mentions']} state-entry mentions because {D['multi_state_entries']} entries cover multiple states",
    "This is a mixed inventory, not 632 distinct demand-response programs",
], Inches(0.8), Inches(1.6), Inches(11.4), Inches(4.8), size=19)

# 3. Source and entry type
slide = slide_with_title("Source and entry type")
picture(slide, "fig1_source_entry_type.png", Inches(0.75), Inches(1.55), width=Inches(8.0))
bullets(slide, [
    f"Base: {D['entries_by_source']['Base']} entries",
    f"LBNL: {D['entries_by_source']['LBNL']} program entries",
    f"FEMP: {D['entries_by_source']['FEMP']} rates and programs",
    "Program riders are counted with program entries; rate riders with rate entries",
], Inches(8.7), Inches(1.8), Inches(3.6), Inches(4.5), size=14)

# 4. Geography and categories
slide = slide_with_title("Geographic coverage and offering categories")
picture(slide, "fig2_state_coverage.png", Inches(0.45), Inches(1.5), width=Inches(5.9))
picture(slide, "fig3_category_incidence.png", Inches(6.75), Inches(1.5), width=Inches(5.9))
note(slide, "Multi-state entries count once in each state. Category counts overlap when an entry has more than one category.")

# 5. Dispatch and disclosure
slide = slide_with_title("Dispatchability and published detail")
picture(slide, "fig4_dispatchability.png", Inches(0.45), Inches(1.5), width=Inches(5.9))
picture(slide, "fig5_field_coverage.png", Inches(6.75), Inches(1.5), width=Inches(5.9))
dispatchable = D["dispatchability"]["Dispatchable"] + D["dispatchability"]["Both"]
note(slide, f"{dispatchable} entries are classified as dispatchable or both; blank detail fields can mean not applicable or not reported.")

# 6. Independent EIA context
slide = slide_with_title("EIA-861 provides separate context on reported industrial DR")
picture(slide, "fig7_eia_industrial_mw_forecast.png", Inches(0.45), Inches(1.55), width=Inches(8.1))
trend = E["trend_tests_2014_2024"]["potential_mw_ind"]
bullets(slide, [
    f"2024 reported potential: {E['potential_mw_ind_2024'] / 1000:.1f} GW",
    f"2014–2024: {trend['first'] / 1000:.1f} to {trend['last'] / 1000:.1f} GW",
    f"Balanced panel: {E['balanced_panel_utility_states']} utility-state reporters",
    "EIA figures are not matched to individual inventory entries",
], Inches(8.6), Inches(1.75), Inches(3.7), Inches(4.6), size=14)

# 7. Spending and regional reporting
slide = slide_with_title("EIA reporting varies by year and region")
picture(slide, "fig8_eia_cost_and_size.png", Inches(0.45), Inches(1.55), width=Inches(6.0))
picture(slide, "fig9_eia_regional.png", Inches(6.65), Inches(1.55), width=Inches(6.0))
note(slide, E["note_reporting"])

# 8. Use and next steps
slide = slide_with_title("Use the inventory as a reviewable catalog")
bullets(slide, [
    "The GitHub Pages home map searches the 632-entry merged Rates & Programs Database",
    "Open any row for source detail; verify current terms with the utility",
    f"{D['eligibility_review_entries']} eligibility-screened entries carry a review flag; 34 added rows have a possible-duplicate flag",
    "Improve field coverage within relevant entry types and continue reviewing duplicate and eligibility flags",
    "Keep entry type, source, and multi-state counting visible when interpreting totals",
], Inches(0.8), Inches(1.55), Inches(11.6), Inches(4.9), size=17)
note(slide, "Data, scripts, and the merged workbook are maintained in the REFLEX Utility Programs repository.")

out = ROOT / "deck" / "REFLEX_Task2.6_rates_programs_results_DRAFT.pptx"
prs.save(out)
print(f"Wrote {out}")
