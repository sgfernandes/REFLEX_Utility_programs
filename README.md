# REFLEX Utility Rates & Programs Explorer

This repository supports REFLEX Task 2.6 (Utility Programs & Rates) and Milestone 2.2.4. Its primary product is a searchable map and analysis of the merged **632-entry Rates & Programs Database**. The inventory includes rates, rate riders, programs, and program riders; it is not a count of 632 distinct demand-response programs.

The repository also retains an industrial-program coding pipeline. Its 338-row coded input is a supporting source used to add industrial-relevant LBNL and REFLEX records to the merged database. Analyses of the public inventory use the 632-entry file. EIA-861 trends are reported as a separate context series.

```
data/raw/   source workbooks and FEMP input
pipeline/   build_dataset.py       industrial-program merge input + QA
            build_rates_programs.py merged 632-entry workbook, CSV, and JSON
            fetch_eia861.py        EIA Form 861 demand-response panel
analysis/   run_analysis.py        632-entry inventory summaries + separate EIA context
docs/       index.html             public 632-entry map and searchable table
paper/      build_paper.py         Word draft generated from analysis/results.json
deck/       build_deck.py          PowerPoint draft generated from analysis/results.json
```

## Rebuild

```bash
pip3 install --user -r requirements.txt
make all
make serve      # preview at http://localhost:8765
```

`make all` rebuilds the industrial-program merge input, EIA panel, 632-entry database, analysis figures and tables, public site assets, paper, and deck. The rates build uses the cached EIA-861 2024 zip at `~/.cache/reflex/eia861/f8612024.zip`; run `make eia` if it is not present.

## Current merged database

The current build is dated Dec. 18, 2026 and contains **632 entries**:

- 266 base entries from the LBNL Rates and Programs Database
- 52 industrial-relevant program additions from the LBNL demand flexibility dataset
- 314 records from the FEMP Utility Program Navigator

There are 385 rates, 26 rate riders, 159 programs, and 62 program riders. The inventory covers 49 states plus the District of Columbia (50 jurisdictions) and 197 utilities or administrators; Alaska has no entry in this build. Twenty-seven entries span multiple states, so state-level counts include 715 entry-state mentions. Thirty-four added rows retain a possible-duplicate flag for review.

The merge removes residential base records, screens LBNL additions to industrial-relevant C&I types, and classifies FEMP demand-response and time-variable-pricing entries from their summaries. Entries with unstated customer class are retained with a review flag. FEMP rows contain the source summary and may not have tariff-level details.

Analysis outputs in `analysis/results.json`, `analysis/figures/`, and `analysis/tables/` read from `data/rates_programs.csv`. The 632-entry analysis is descriptive: categories can overlap, multi-state entries count in each listed state, and blank detail fields may mean not applicable or not reported. EIA-861 data are not linked record-by-record to the inventory.

## Supporting industrial-program coding pipeline

`make data` creates `data/industrial_programs.csv`, `data/industrial_programs.json`, the augmented workbook, a coding queue, and `data/qa_report.md`. The current build contains 338 industrial-program records; 92 are coded as industrial-relevant, representing 80 unique programs. This smaller data product is an input to the merged 632-entry Rates & Programs Database, not the denominator for the current inventory analysis.

In `pipeline/manual_coding.csv`, team-coded fields override source values on rebuild. Update notice text, event limits, incentives, minimum size, participation pathway, penalties, baseline, contract term, program status, and wholesale linkage there. Set `coding_status` to `coded` or `verified`, record the coder/date, or use `excluded` for a false positive. Review the QA report after `make data`.

## Analysis and outputs

`analysis/run_analysis.py` produces:

- source and entry-type counts, state and region coverage, category incidence, dispatchability, and field coverage for the 632 entries
- EIA-861 industrial demand-response history, regional summaries, and statistical context forecasts
- `analysis/results.json`, which supplies the generated paper and deck

Run individual outputs with `make analysis`, `make paper`, or `make deck`. The generated Word file is `paper/REFLEX_ACEEE2027_rates_programs_inventory_DRAFT.docx`; the PowerPoint is `deck/REFLEX_Task2.6_rates_programs_results_DRAFT.pptx`.

## Source files

Pipeline inputs are in `data/raw/` and paths are set in `pipeline/config.yaml`:

- `lbnl_demand_flexibility_program_data_2026.xlsx`: LBNL demand flexibility program dataset
- `automated_c&I_urls.xlsx`: REFLEX automated C&I screening and additional-program list
- `rates_programs_database_121726.xlsx`: LBNL Rates and Programs Database base, Dec. 17, 2026
- `femp_utility_navigator_20251103.csv`: FEMP Utility Program Navigator data, tool updated Sep. 30, 2025

The source workbooks, coded inventory, merged CSV/JSON/workbook, analysis code, and output figures are maintained in this repository. Verify current program and tariff terms with the utility before relying on them.

## GitHub Pages

The static site is in `docs/` and needs no API keys. Enable GitHub Pages from branch `main`, folder `/docs`. Both `index.html` and `programs.html` render the same 632-entry database from `docs/data/rates_programs.json` and link the merged workbook at `docs/data/rates_and_programs_database.xlsx`; the site build copies the home page to the compatibility route so they stay aligned.
