# REFLEX Task 2.6 program dataset - one command rebuilds everything.
# Python is run with -E (ignore PYTHON* env vars); user site-packages hold the dependencies.
PY := python3 -E

.PHONY: all data eia rates analysis site paper deck serve clean

all: data eia rates analysis site paper deck

data:            ## merge sources, de-duplicate, apply team coding, derive fields, QA report
	$(PY) pipeline/build_dataset.py

eia:             ## download (cached) EIA-861 files and build the demand response panel
	$(PY) pipeline/fetch_eia861.py

rates: data      ## Rates & Programs Database + industrial LBNL and FEMP programs (needs `make eia` once for the EIA-861 2024 file)
	$(PY) pipeline/build_rates_programs.py
	mkdir -p docs/data
	cp data/rates_and_programs_database.xlsx docs/data/

analysis: rates  ## 632-entry inventory analysis and separate EIA context -> results + figures
	$(PY) analysis/run_analysis.py

site: rates analysis   ## publish the merged dataset asset used by the explorer
	mkdir -p docs/data
	cp data/rates_and_programs_database.xlsx docs/data/
	cp docs/index.html docs/programs.html
	rm -f docs/data/programs.json docs/data/reflex_industrial_program_data_2026.xlsx

paper: analysis
	$(PY) paper/build_paper.py

deck: analysis
	$(PY) deck/build_deck.py

serve:           ## preview the explorer at http://localhost:8765
	cd docs && python3 -m http.server 8765

clean:
	rm -rf analysis/figures/*.png analysis/tables/*.csv analysis/results.json
