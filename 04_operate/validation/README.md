# Independent validation: Zetek-MSK-CHORD

Reviewer: Filip Karika. Reviewed author: Ondřej Zetek.

Read `../output/filip_karika_independent_validation_report.pdf` first. It contains
the findings, all ten validation areas, the main results and the limits.
This folder supplies the verification code and aggregate evidence. It contains
no patient-level records or model files; use the assigned peer hand-in as input.

## What was verified

- **542 independent numerical comparisons**, all within recorded tolerances.
- **44 unmodified package tests passed**, including 6 real-data tests.
- **Analysis notebooks 09-11 re-performed**, including 50 bootstrap refits and
  five additional training seeds. All 15 compared result tables match, as do the
  interval values for all 6,003 test patients (maximum difference 0).
- **Public interface checked**: a fresh champion fit matches all 6,003 saved
  risks exactly; command-line scoring, the synthetic demo, save/load and invalid
  input cases pass.
- **Additional design checks**: treatment timing, regimen and histology counts;
  exploratory sex/race calibration. These support the report's qualifications,
  without establishing treatment effects or certifying fairness.

| Independent calculation | Comparisons |
|---|---:|
| Prediction, cross-validation, calibration and uncertainty summaries | 221 |
| Survival estimates and intervals | 52 |
| Treatment comparisons | 46 |
| Raw-data alignment and segmented results | 223 |

`number_checks.csv` retains each actual value, reference, difference and tolerance.
Our separate weighted Cox solver solves the score equation directly; the author's
lifelines optimiser gives slightly different fitted HRs. The largest difference
is 0.0000349 (primary: 0.9849773 versus 0.9850122), with a recorded tolerance of
0.0001. Report this as about 0.985, since it is near a two-decimal rounding
boundary. Primary bootstrap HR endpoints agree within 0.000001.

Both submitted censoring-weight conventions were reproduced: the main library
Brier uses survival at event time; the custom paired/decision calculation uses
the value just before it. Small tied-time differences remain in the evidence.

## Reproduce the independent calculations

Use Python **3.12**. From this folder, activate a separate environment and install
`requirements-validation.txt`. These pins match the environment used for our
calculations and PDF; `environment.json` records its numerical libraries.

```bash
python3.12 -m venv /tmp/chord-validation-env
source /tmp/chord-validation-env/bin/activate
python -m pip install -r requirements-validation.txt
export CHORD_REVIEW_ROOT="/path/to/Zetek-MSK-CHORD"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
python verify_numbers.py prediction
python verify_numbers.py survival
python verify_causal.py
python verify_raw_and_segments.py
python summarize_checks.py
python check_design.py
```

These scripts read the original hand-in and write aggregate evidence here. The
three `verify_*` scripts do not import the author's modelling helpers. A failed
comparison exits with a nonzero status. `check_design.py` adds the timing and
demographic checks; excluding delayed treatment starts is a diagnostic, not a
valid causal correction. Bootstrap calculations can take several minutes.

## Re-perform the author's code and interface

**Make a working copy of the peer folder first.** The author's notebooks overwrite
their outputs. Set the following paths to absolute locations; keep the original
hand-in unchanged.

```bash
export CHORD_WORK_COPY="/path/to/working-copy/Zetek-MSK-CHORD"
export VALIDATION_DIR="/path/to/04_operate/validation"
cd "$CHORD_WORK_COPY/code"
uv sync --frozen --python 3.12
uv run --frozen pytest --junitxml="$VALIDATION_DIR/package_tests.xml"
uv run --frozen python "$VALIDATION_DIR/check_integration.py" --project "$CHORD_WORK_COPY" --output "$VALIDATION_DIR"
uv run --frozen python "$VALIDATION_DIR/reperform_notebook.py" --project "$CHORD_WORK_COPY" --notebook 09_assurance_backtest.ipynb > "$VALIDATION_DIR/reperform09.log" 2>&1
uv run --frozen python "$VALIDATION_DIR/reperform_notebook.py" --project "$CHORD_WORK_COPY" --notebook 10_assurance_uncertainty.ipynb > "$VALIDATION_DIR/reperform10.log" 2>&1
uv run --frozen python "$VALIDATION_DIR/reperform_notebook.py" --project "$CHORD_WORK_COPY" --notebook 11_assurance_stress.ipynb > "$VALIDATION_DIR/reperform11.log" 2>&1
uv run --frozen python "$VALIDATION_DIR/compare_reruns.py" --original "$CHORD_REVIEW_ROOT" --rerun "$CHORD_WORK_COPY"
```

The runner executes every notebook code cell unchanged in its own Python process
with noninteractive plots. Each command must finish successfully before comparing
outputs. The integration check briefly writes a model, IDs and predictions in
its output directory, then deletes these temporary files after successful checks.

The fresh executions use **the author's `uv.lock`**, separately from our numerical
environment. Versions are in `runtime_environment.json`. On macOS, follow the
author's documented `brew install libomp` requirement. In our isolated run the
already-installed Torch wheel supplied OpenMP instead, via `DYLD_LIBRARY_PATH`
pointing to `code/.venv/lib/python3.12/site-packages/torch/lib`. XGBoost and Torch
were not imported in the same process, as the author's README requires.

## Find the evidence

| File | Meaning |
|---|---|
| `summary.json`, `number_checks.csv` | All 542 independent comparisons |
| `independent_*.csv`, `*_checks.csv`, `primary_bootstrap.json` | Detailed numerical results |
| `reperform09.log`, `reperform10.log`, `reperform11.log` | Successful notebook executions |
| `reperformed_file_comparisons.csv`, `reperform_comparisons.json` | Regenerated output comparisons |
| `package_tests.xml`, `package_tests_summary.json` | 44 passing tests |
| `integration_checks.json`, `cli_*.log` | Public API, CLI and input handling |
| `design_checks.json` | Regimen, histology, timing and exploratory sensitivity |
| `demographic_calibration.csv` | Exploratory sex/race calibration; case mix is not controlled |
| `original_sha256.json` | Original peer-file fingerprints for preservation checks |

All 411 fingerprinted peer files were checked again and remained unchanged.

## Rebuild the PDF

In the numerical environment, from this folder:

```bash
python build_report.py
```

This writes the PDF to `../output/` and a readable Markdown companion to
`../report/`. Keep these folders together when extracting the evidence ZIP.

## Limits

Full hyperparameter searches were not rerun and no new external-hospital cohort
was available. The saved OOF results were independently recalculated; this does
not retrain every candidate. All eight causal point estimates were recalculated,
but bootstrap intervals only for the primary comparison. Matching bootstrap
outputs does not establish their coverage or the causal assumptions. Historical
one-time use of the test set and static NLP-field availability cannot be proved
from the supplied files. Clinical deployment is outside this review.
