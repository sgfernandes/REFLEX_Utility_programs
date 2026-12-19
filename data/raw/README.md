# Source data (pipeline inputs)

| File | Description | Used by |
|---|---|---|
| `lbnl_demand_flexibility_program_data_2026.xlsx` | LBNL Energy Markets & Planning demand flexibility program dataset (294 records, 71 coded fields; sheets `Introduction`, `data_dictionary`, `data`) | `pipeline/build_dataset.py` |
| `rates_programs_database_121726.xlsx` | LBNL Rates and Programs Database, Dec. 17, 2026 version (sheet `Industrial Rates and Programs`, 268 rows; `READ ME`) | `pipeline/build_rates_programs.py` |
| `femp_utility_navigator_20251103.csv` | FEMP Utility Program Navigator data file (https://www1.eere.energy.gov/apps/femp/maps/utility_navigator/utility_navigator_20251103.csv; tool updated Sep. 30, 2025) | `pipeline/build_rates_programs.py` |
| `automated_c&I_urls.xlsx` | REFLEX Task 2.6 screening of Automated C&I programs (sheet `screening`) and additional candidate programs (sheet `additional_programs`), with source URLs | `pipeline/build_dataset.py` |

EIA Form 861 files are not stored here. `pipeline/fetch_eia861.py` downloads them from eia.gov on demand and caches them outside the repo.

The pipeline's augmented, industrial-focused output is `data/reflex_industrial_program_data_2026.xlsx`; the files here are never modified.

To update the data, replace or extend these workbooks, run `make all`, then review `data/qa_report.md`.
