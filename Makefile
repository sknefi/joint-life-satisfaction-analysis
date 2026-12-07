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
	@echo "Available commands:"
	@echo "  make          Print the EVS-focused dataset profile"
	@echo "  make profile  Print the EVS-focused dataset profile"
	@echo "  make profile-all  Print the complete joint EVS/WVS profile"
	@echo "  make report   Print and save the EVS profile to $(PROFILE_REPORT)"
	@echo "  make data     Build and validate $(PARQUET_DATA)"
	@echo "  make setup    Create the environment and install requirements"
	@echo "  make test     Run unit tests"
	@echo "  make check    Compile modules and run unit tests"
	@echo "  make train    Tune models using training-only validation"
	@echo "  make inference  Weighted descriptions and approximate intervals"
	@echo "  make develop-reports  Render the three Develop PDF reports"
	@echo "  make predict-example  Predict synthetic example profiles"
	@echo "  make verify-production  Saved-model and installed-command checks"
	@echo "  make package  Build wheel and source distribution"
	@echo "  make audit-supplements  Training-only loss and three-seed diagnostics"
	@echo "  make submission  Assemble a data-free submission ZIP"
	@echo "  make assure-setup  Prepare separate Python 3.12 assurance environment"
	@echo "  make assure-check  Run synthetic assurance and existing tests"
	@echo "  make assure-seal  Seal the protocol before test access"
	@echo "  make assure-backtest  Evaluate frozen candidates or reuse sealed results"
	@echo "  make assure-verify  Verify saved probabilities and country intervals"
	@echo "  make assure-report  Build Part I PDF from aggregates"
	@echo "  make assure-uncertainty  Check uncertainty from saved Part I predictions"
	@echo "  make assure-uncertainty-report  Build Part II PDF from aggregates"
	@echo "  make assure-stress  Check training support and synthetic stress scenarios"
	@echo "  make assure-stress-report  Build Part III PDF from aggregates"
	@echo "  make assure-restore-split  Restore a missing original split without training"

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
