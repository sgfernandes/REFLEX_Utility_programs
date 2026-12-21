# REFLEX Industrial Load Flexibility Program Explorer

This repository supports REFLEX Task 2.6 (Utility Programs & Rates) and Milestone 2.2.4 (program technical brief). It contains:

- a repeatable dataset of utility demand-flexibility programs open to industrial customers
- the Rates and Programs Database merged with the industrial programs from the LBNL and FEMP sources (no residential, de-duplicated)
- a searchable map and table site for GitHub Pages, with the 632-entry Rates & Programs Database as the home page and the industrial program explorer at `programs.html`
- an analysis of the data: descriptive statistics, machine learning, and EIA-861 forecasts
- a conference paper draft and a results deck

```
data/raw/   source workbooks (pipeline inputs)
pipeline/   build_dataset.py   merge sources -> data/programs.csv, docs/data/programs.json,
                               data/reflex_industrial_program_data_2026.xlsx, coding queue, QA report
            fetch_eia861.py    EIA Form 861 demand-response panel 2013-2024 (cached download)
            build_rates_programs.py  Rates & Programs Database + LBNL industrial + FEMP -> data/rates_and_programs_database.xlsx,
                               data/rates_programs.csv, docs/data/rates_programs.json (runs femp_classify.py, merge_rates_programs.py)
            config.yaml        input paths, regions, which program types count as industrial-relevant
            manual_coding.csv  team-maintained coding; created on first run, never overwritten
analysis/   run_analysis.py    -> results.json, figures/, tables/
docs/       static site (index.html + rates.js for the 632-entry database; programs.html + app.js for the industrial explorer; style.css, vendor/, data/) <- GitHub Pages root
paper/      build_paper.py     -> REFLEX_ACEEE2027_industrial_programs_DRAFT.docx; ACEEE_SSI2027_proposal.md
deck/       build_deck.py      -> REFLEX_Task2.6_programs_results_DRAFT.pptx (uses the Task 2.6 slide master)
```

## Rebuild everything

```bash
pip3 install --user -r requirements.txt
make all        # data -> eia -> rates -> analysis -> site -> paper -> deck
make serve      # preview the explorer at http://localhost:8765
```

The repository is self-contained, so a fresh clone rebuilds everything:

- **Pipeline inputs** are in `data/raw/` (paths are set in `pipeline/config.yaml`):
  - `lbnl_demand_flexibility_program_data_2026.xlsx`: LBNL demand flexibility program dataset
  - `automated_c&I_urls.xlsx`: REFLEX Automated C&I screening and additional-programs list
  - `rates_programs_database_121726.xlsx`: LBNL Rates and Programs Database (base for the merged database, Dec. 17, 2026 version)
  - `femp_utility_navigator_20251103.csv`: data file behind the [FEMP Utility Program Navigator](https://www.energy.gov/cmei/femp/femp-utility-program-navigator) (tool last updated Sep. 30, 2025; re-checked Dec. 18, 2026, unchanged)
- **EIA-861 zips** are downloaded on first run and cached in `~/.cache/reflex/eia861`. The processed panel is committed as `data/eia861_dr_panel.csv`.
- **Deck template:** `deck/template/reflex_task26_master.pptx` holds only the REFLEX Task 2.6 slide master and layouts. To use a different template, pass its path: `python3 deck/build_deck.py path/to/template.pptx`.

## Updating the dataset (the repeatable process)

1. **New source data.** Drop in a new LBNL release or add rows to the screening workbook, then run `make data`.
   - New candidates are de-duplicated against coded programs.
   - Remaining candidates are appended to `pipeline/manual_coding.csv` with `coding_status = to_code`.
2. **Code programs.** In `pipeline/manual_coding.csv`, fill in any field: notice text, event limits, incentives, plus the REFLEX-specific fields `industrial_eligible`, `min_size_kw`, `participation_pathway`, `penalty_type`, `baseline_method`, `contract_term_months`, `program_status` and `wholesale_linkage`. Rows may also be added for LBNL records (by `program_id`) to fill REFLEX fields.
   - Set `coding_status` to `coded` (or `verified`), and record `coder` and `coded_date`.
   - Non-empty values here override the source on every run.
   - Set `coding_status = excluded` to drop a false positive from the industrial sample. Coding `industrial_eligible = 0` (commercial / small-business only) also removes a program from the industrial sample.
3. **Review `data/qa_report.md`.** It lists every automated de-duplication and URL match, plus validation issues.
4. **Run `make all`.** Statistics, figures, paper and deck all regenerate from the same data. Every number in the paper and deck is read from `analysis/results.json`.

## Augmented dataset: `data/reflex_industrial_program_data_2026.xlsx`

Built on every `make data` (and copied to `docs/data/` for download from the explorer). It closes the industrial gap in the LBNL workbook, which itself is never modified:

- adds the large C&I curtailment, interruptible and standby-generator programs that the LBNL technology screen excluded, plus REFLEX-screened programs in under-covered regions (Midwest, Texas, Southeast)
- adds the REFLEX industrial fields (see step 2 above)
- adds `program_key` / `n_states` so multi-state programs are counted once
- adds normalized notice (minutes, tier) and payments ($/kW-yr, $/kWh)
- repairs garbled characters in LBNL free text

Sheets: `Introduction`, `data_dictionary` (LBNL vs. REFLEX origin of every field), `industrial_programs`, `all_programs`.

**Coding status (Dec. 10, 2026).** The 38 queued industrial candidates and the REFLEX fields for all 66 LBNL industrial records were coded from utility program pages, tariffs and manuals with AI assistance (`coder` column). They are **pending team review**: check `notes` for dated or partial sources before citing a program. Known follow-ups:

- add CPS Energy "Demand Response – Large Commercial"
- add an Oregon record for Pacific Power Wattsmart Business DR
- complete SDG&E Capacity Bidding and United Illuminating, whose source pages could not be read

## Merged Rates and Programs Database: `data/rates_and_programs_database.xlsx`

Built by `make rates` (and copied to `docs/data/` for download from the rates page). It starts from the Rates and Programs Database and adds industrial programs from two sources:

- **LBNL demand flexibility dataset.** Residential records are removed. C&I records of an industrial-relevant type (Automated C&I, Agriculture, Aggregator, Battery storage, Thermal storage) are added, one row per program, with the REFLEX coding (minimum size, penalty, contract term, enrollment pathway, baseline). Small-commercial thermostat, HVAC and water-heater programs are left out.
- **FEMP Utility Program Navigator.** Demand response and time-variable pricing entries only. FEMP has no customer-class field, so class is inferred from each summary (`femp_classify.py`). Residential, commercial-only, mass-market device, EV and natural-gas entries are removed. Entries with no stated class are kept and marked "review".

**De-duplication.** New rows are matched to existing rows by state, utility (including parent companies, e.g. Northern States Power = Xcel Energy) and program-name similarity, with rate codes required to agree.
- Matches at similarity 0.85 or above are skipped. Matches from 0.60 to 0.85 were reviewed by hand; the decisions are recorded in `FORCE_DUP*` / `FORCE_DISTINCT` in `merge_rates_programs.py`.
- Exact duplicates inside the base are removed, keeping the more complete row.
- A final check fails the build if two rows share a utility, program name and state.
- Rows that share a name but not a state are state-specific tariffs.

The workbook adds three columns (`Data Source`, `Eligibility Screen (merge)`, `Duplicate Check (merge)`) and a `Merge Notes` sheet that lists every skipped duplicate and every removed program.

**Current build (Dec. 18, 2026):** 632 entries. That is 266 base rows (268 minus 2 duplicates; there were no residential base rows), 52 LBNL programs and 314 FEMP programs. 149 candidates were skipped as duplicates, and 34 added rows still carry a "possible duplicate" flag for team review. FEMP rows carry only FEMP's summary text, so their tariff detail columns are blank.

## Publishing the explorer on GitHub Pages

The site in `docs/` is fully static and needs no API keys. It vendors d3 v7.9.0, topojson-client 3.1.0 and the us-atlas 3.0.1 Albers USA states file.

1. Create the GitHub repository and push this folder.
2. Go to **Settings → Pages → Build and deployment → Deploy from a branch**, then choose `main` and `/docs`.

This repository is public. `data/raw/`, `data/programs.csv` and `docs/data/programs.json` include the source workbooks, screening notes and program URLs.

## Method notes and caveats

- **Industrial-relevant sample.** Coded C&I programs of type Automated C&I, Large C&I DR, Interruptible/Curtailment, Standby generator, Agriculture, Battery storage, Thermal storage or Aggregator, excluding records coded `excluded` or `industrial_eligible = 0`. Agricultural pumping programs are kept per REFLEX scope (industrial, agricultural and water loads). Multi-state programs are counted once (`program_key`) in program-level statistics.
- **Scope.** Utility-administered programs only. RTO/ISO and curtailment-service-provider programs are not covered.
- **Notice.** `notice_minutes_min` is the *shortest* notice the program allows, parsed from free text by rules. Spot-check it before citing.
- **Payment normalization.** `$/kW per month` values are multiplied by the number of event-season months to give $/kW-yr.
- **EIA-861 data.**
  - 2013 industrial enrollment is an outlier, so trend tests use 2014–2024.
  - SCE's reported industrial potential changed from 3,051 MW (2014) to 166 MW (2016), and PG&E stops reporting after 2016.
  - RTO/ISO-direct industrial DR is mostly absent from utility reporting.
  - A balanced panel of utility-states that report every year is provided as the preferred trend signal.
- **ML.** Small samples, so treat results as exploratory. Cluster count is chosen by silhouette among solutions with 3–6 clusters and at least 3 programs per cluster. Stability is checked with bootstrap ARI.
- **Forecasts.** Business-as-usual statistical baselines. The model is selected by a 3-year holdout backtest.
