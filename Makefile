PYTHON ?= .venv/bin/python
PYTHON_BASE ?= python3.12
PROFILE_SCRIPT := scripts/profile_dataset.py
DATA_SCRIPT := scripts/build_evs_parquet.py
PROFILE_REPORT := 01_define/report/data_profile_evs.md
PARQUET_DATA := data/processed/evs_v5_0.parquet
REQUIREMENTS_STAMP := $(dir $(PYTHON)).project-installed

.DEFAULT_GOAL := profile

.PHONY: profile profile-all report data setup test check help train inference audit-supplements define-continuity develop-reports predict-example verify-production package submission

profile: $(PYTHON)
	@$(PYTHON) $(PROFILE_SCRIPT) --study EVS

profile-all: $(PYTHON)
	@$(PYTHON) $(PROFILE_SCRIPT) --study all

report: $(PYTHON)
	@$(PYTHON) $(PROFILE_SCRIPT) --study EVS --output $(PROFILE_REPORT)

data: $(REQUIREMENTS_STAMP)
	@$(PYTHON) $(DATA_SCRIPT) --output $(PARQUET_DATA)

setup: $(REQUIREMENTS_STAMP)
	@echo "Virtual environment ready: $(PYTHON)"

test: $(REQUIREMENTS_STAMP)
	@PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -p 'test_*.py'

check: $(REQUIREMENTS_STAMP)
	@$(PYTHON) -m compileall -q scripts src tests
	@PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -p 'test_*.py'
	@echo "Project checks passed."

help:
	@echo "START HERE - README.md and docs/CODE_GUIDE.md"
	@echo "  make assure-setup    Install the review environment (Python 3.12.14)"
	@echo "  make demo            Predict 3 invented profiles; no survey needed"
	@echo "  make assure-check    Run synthetic tests; no survey needed"
	@echo "  make assure-reports  Rebuild all 3 Assure PDFs from saved results"
	@echo ""
	@echo "ASSURE - prepared .venv-assure; calculation needs local survey/archives"
	@echo "  make assure-seal                Check and seal the frozen Part I plan"
	@echo "  make assure-backtest            Evaluate frozen candidates or reuse sealed results"
	@echo "  make assure-verify              Verify saved predictions and country intervals"
	@echo "  make assure-uncertainty         Recalculate Part II from saved predictions"
	@echo "  make assure-restore-split       Restore a missing original split without training"
	@echo "  make assure-stress              Check training support and invented scenarios"
	@echo "  make assure-report              Render Part I PDF only"
	@echo "  make assure-uncertainty-report  Render Part II PDF only"
	@echo "  make assure-stress-report       Render Part III PDF only"
	@echo ""
	@echo "ORIGINAL DATA / DEVELOP WORKFLOW - .venv; see docs/REPRODUCING.md"
	@echo "  make setup             Install the full .venv environment"
	@echo "  make data              Build and validate $(PARQUET_DATA)"
	@echo "  make / make profile    Profile EVS (requires source survey)"
	@echo "  make profile-all       Profile the joint EVS/WVS dataset"
	@echo "  make report            Save the EVS profile to $(PROFILE_REPORT)"
	@echo "  make train             Train/tune models; writes Develop artifacts"
	@echo "  make inference         Weighted descriptions and approximate intervals"
	@echo "  make audit-supplements Training-only loss and seed diagnostics"
	@echo "  make define-continuity Check the original Define-to-Develop mapping"
	@echo "  make develop-reports   Render Develop PDFs from saved results"
	@echo "  make predict-example   Original prediction shortcut using .venv"
	@echo "  make verify-production Saved-model parity and installed-command checks"
	@echo "  make test / make check Run tests / compile and test"
	@echo "  make package           Build wheel and source distribution"
	@echo "  make submission        Build a data-free hand-in ZIP"

$(PYTHON):
	$(PYTHON_BASE) -m venv $(patsubst %/bin/python,%,$(PYTHON))

$(REQUIREMENTS_STAMP): pyproject.toml requirements-lock.txt | $(PYTHON)
	$(PYTHON) -m pip install -r requirements-lock.txt
	$(PYTHON) -m pip install --no-build-isolation --no-deps -e .
	@touch $(REQUIREMENTS_STAMP)

train: $(REQUIREMENTS_STAMP)
	@OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 $(PYTHON) -c 'from evs_model.cli import train_main; train_main()'

inference: $(REQUIREMENTS_STAMP)
	@OPENBLAS_NUM_THREADS=1 $(PYTHON) -c 'from evs_model.cli import infer_main; infer_main()'

audit-supplements: $(REQUIREMENTS_STAMP)
	@OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 $(PYTHON) scripts/run_audit_supplements.py

define-continuity: $(REQUIREMENTS_STAMP)
	@OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 $(PYTHON) scripts/check_define_continuity.py

develop-reports: $(REQUIREMENTS_STAMP)
	@MPLCONFIGDIR=.cache/matplotlib $(PYTHON) scripts/build_develop_reports.py

predict-example: $(REQUIREMENTS_STAMP)
	@$(dir $(PYTHON))evs-predict --input examples/respondents.csv --output examples/predictions.csv

verify-production: $(REQUIREMENTS_STAMP)
	@OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 $(PYTHON) scripts/verify_production.py

package: $(REQUIREMENTS_STAMP)
	@$(PYTHON) -m build --no-isolation

submission: package
	@$(PYTHON) scripts/build_submission.py

# Assure uses a separate Python 3.12 environment; Develop commands are unchanged.
ASSURE_PYTHON ?= .venv-assure/bin/python
.PHONY: assure-setup assure-seal assure-check assure-backtest assure-verify assure-report assure-uncertainty assure-uncertainty-report assure-stress assure-stress-report assure-restore-split

assure-setup:
	python3.12 -m venv .venv-assure
	$(ASSURE_PYTHON) -m pip install -r requirements-assure-lock.txt
	$(ASSURE_PYTHON) -m pip install --no-build-isolation --no-deps -e .

assure-seal:
	@PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=4 $(ASSURE_PYTHON) scripts/run_assure_backtest.py --root . --seal-only

assure-check:
	@PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=4 $(ASSURE_PYTHON) -m unittest discover -s tests -p 'test_*.py'

assure-backtest:
	@PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=4 $(ASSURE_PYTHON) scripts/run_assure_backtest.py --root .

assure-report:
	@PYTHONPATH=src MPLCONFIGDIR=.cache/matplotlib $(ASSURE_PYTHON) scripts/build_assure_reports.py

assure-verify:
	@PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 $(ASSURE_PYTHON) scripts/verify_assure.py

assure-uncertainty:
	@PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 $(ASSURE_PYTHON) scripts/run_assure_uncertainty.py --root .

assure-uncertainty-report:
	@PYTHONPATH=src MPLCONFIGDIR=.cache/matplotlib $(ASSURE_PYTHON) scripts/build_assure_uncertainty_report.py

assure-stress:
	@PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 $(ASSURE_PYTHON) scripts/run_assure_stress.py --root .

assure-stress-report:
	@PYTHONPATH=src MPLCONFIGDIR=.cache/matplotlib $(ASSURE_PYTHON) scripts/build_assure_stress_report.py

assure-restore-split:
	@PYTHONPATH=src $(ASSURE_PYTHON) scripts/restore_assure_split.py --root .

# Data-free shortcuts for a new reviewer; existing targets above are unchanged.
.PHONY: demo assure-reports
demo:
	@PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 $(ASSURE_PYTHON) -c 'from evs_model.cli import predict_main; raise SystemExit(predict_main())' --input examples/respondents.csv --output examples/predictions.csv

assure-reports: assure-report assure-uncertainty-report assure-stress-report
