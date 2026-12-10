# REFLEX Industrial Load Flexibility Program Explorer

This repository supports REFLEX Task 2.6 (Utility Programs & Rates) and Milestone 2.2.4 (program technical brief). It contains:

- a repeatable dataset of utility demand-flexibility programs open to industrial customers
- a searchable map and table site for GitHub Pages
- an analysis of the data: descriptive statistics, machine learning, and EIA-861 forecasts
- a conference paper draft and a results deck

```
data/raw/   source workbooks (pipeline inputs)
pipeline/   build_dataset.py   merge sources -> data/programs.csv, docs/data/programs.json, coding queue, QA report
            fetch_eia861.py    EIA Form 861 demand-response panel 2013-2024 (cached download)
            config.yaml        input paths, regions, which program types count as industrial-relevant
            manual_coding.csv  team-maintained coding; created on first run, never overwritten
analysis/   run_analysis.py    -> results.json, figures/, tables/
docs/       static explorer (index.html, app.js, style.css, vendor/, data/)  <- GitHub Pages root
paper/      build_paper.py     -> REFLEX_ACEEE2027_industrial_programs_DRAFT.docx; ACEEE_SSI2027_proposal.md
deck/       build_deck.py      -> REFLEX_Task2.6_programs_results_DRAFT.pptx (uses the Task 2.6 slide master)
```

## Rebuild everything

```bash
pip3 install --user -r requirements.txt
make all        # data -> eia -> analysis -> site -> paper -> deck
make serve      # preview the explorer at http://localhost:8765
```

The repository is self-contained, so a fresh clone rebuilds everything:

- **Pipeline inputs** are in `data/raw/` (paths are set in `pipeline/config.yaml`):
  - `lbnl_demand_flexibility_program_data_2026.xlsx`: LBNL demand flexibility program dataset
  - `automated_c&I_urls.xlsx`: REFLEX Automated C&I screening and additional-programs list
- **EIA-861 zips** are downloaded on first run and cached in `~/.cache/reflex/eia861`. The processed panel is committed as `data/eia861_dr_panel.csv`.
- **Deck template:** `deck/template/reflex_task26_master.pptx` holds only the REFLEX Task 2.6 slide master and layouts. To use a different template, pass its path: `python3 deck/build_deck.py path/to/template.pptx`.

## Updating the dataset (the repeatable process)

1. **New source data.** Drop in a new LBNL release or add rows to the screening workbook, then run `make data`.
   - New candidates are de-duplicated against coded programs.
   - Remaining candidates are appended to `pipeline/manual_coding.csv` with `coding_status = to_code`.
2. **Code programs.** In `pipeline/manual_coding.csv`, fill in any field: notice text, event limits, incentives, plus the REFLEX-specific fields `industrial_eligible`, `min_size_kw`, `participation_pathway`, `penalty_type`, `baseline_method`, `contract_term_months` and `program_status`.
   - Set `coding_status` to `coded` (or `verified`), and record `coder` and `coded_date`.
   - Non-empty values here override the source on every run.
   - Set `coding_status = excluded` to drop a false positive from the industrial sample.
3. **Review `data/qa_report.md`.** It lists every automated de-duplication and URL match, plus validation issues.
4. **Run `make all`.** Statistics, figures, paper and deck all regenerate from the same data. Every number in the paper and deck is read from `analysis/results.json`.

Known items for reviewers: in the current queue, *National Grid "ConnectedSolutions"* and *Rocky Mountain Power "DR"* may duplicate coded records. Their utility names or program names were too generic to match automatically.

## Publishing the explorer on GitHub Pages

The site in `docs/` is fully static and needs no API keys. It vendors d3 v7.9.0, topojson-client 3.1.0 and the us-atlas 3.0.1 Albers USA states file.

1. Create the GitHub repository and push this folder.
2. Go to **Settings → Pages → Build and deployment → Deploy from a branch**, then choose `main` and `/docs`.

This repository is public. `data/raw/`, `data/programs.csv` and `docs/data/programs.json` include the source workbooks, screening notes and program URLs.

## Method notes and caveats

- **Industrial-relevant sample.** Coded C&I programs of type Automated C&I, Agriculture, Battery storage, Thermal storage or Aggregator, plus queued Large C&I DR, Interruptible and Standby generator programs. Multi-state programs are counted once in program-level statistics.
- **Notice.** `notice_minutes_min` is the *shortest* notice the program allows, parsed from free text by rules. Spot-check it before citing.
- **Payment normalization.** `$/kW per month` values are multiplied by the number of event-season months to give $/kW-yr.
- **EIA-861 data.**
  - 2013 industrial enrollment is an outlier, so trend tests use 2014–2024.
  - SCE's reported industrial potential changed from 3,051 MW (2014) to 166 MW (2016), and PG&E stops reporting after 2016.
  - RTO/ISO-direct industrial DR is mostly absent from utility reporting.
  - A balanced panel of utility-states that report every year is provided as the preferred trend signal.
- **ML.** Small samples, so treat results as exploratory. Cluster count is chosen by silhouette among solutions with 3–6 clusters and at least 3 programs per cluster. Stability is checked with bootstrap ARI.
- **Forecasts.** Business-as-usual statistical baselines. The model is selected by a 3-year holdout backtest.
