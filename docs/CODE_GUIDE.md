# Code guide: what to read and why

[Start here](../README.md) · [Prediction input](PREDICTION_INPUT.md) · [Reproduce results](REPRODUCING.md)

## The project in one picture

```mermaid
flowchart LR
    A[Original survey CSV] --> B[Build EVS Parquet]
    B --> C[Original train and holdout split]
    C --> D[Train and compare models]
    D --> E[Saved champion model]
    F[New respondent CSV] --> G[Validate input]
    G --> E
    E --> H[Ten probabilities and a point score]
    C --> I[Assure: evaluate frozen models]
    E --> I
    I --> J[Saved aggregate results]
    J --> K[PDF reports]
```

Training learns the model. Prediction loads that saved model and applies it to
new inputs. Assure checks the frozen model; rendering a report reads saved
results. These are separate operations.

## Where things live

```text
README.md                    Start, install, demo and report links
docs/                        This guide, input format and reproduction steps
01_define/report/            Original problem-definition report sources
02_develop/                  Training/inference results and Develop reports
03_assure/                   Backtesting, uncertainty and stress results/reports
src/evs_profile/             Read, validate and profile the original survey
src/evs_model/               Models, training, descriptive inference and prediction
src/evs_assure/              Frozen-model evaluation
scripts/                     Commands that run analysis or build reports
models/                      Trained champion, metadata and model card
examples/                    Invented input profiles and reference predictions
notebooks/quickstart.ipynb    Executed prediction walkthrough
tests/                       Synthetic-data tests
data/                        Local source and generated data; obtain separately
04_operate/                  Later course stage
```

Within a course stage, `subject/` holds assignment briefs, `results/` holds
numbers, `report/` holds readable report sources and `output/` holds PDFs.
`local/` means private working files such as respondent IDs and predictions;
these are excluded from Git. A `protocol/` records the fixed evaluation rules.

For Develop, use these current paths:

```text
02_develop/output/                         Current PDFs (2 / 2 / 1 pages)
02_develop/output/archived/                Earlier PDFs; excluded from the ZIP
02_develop/report/                         Current generated Markdown sources
02_develop/figures/cv_curve_readable.png    Current Part II validation curve
```

The older `cv_curve.png` remains as a historical figure. New reports use
`cv_curve_readable.png`.

## Read the model code in this order

| Step | File | What to look for |
|---|---|---|
| 1 | [config.py](../src/evs_model/config.py) | `CORE` lists inputs; `TARGET` is A170; `SUPPORT` and `MISSING` define accepted codes. |
| 2 | [data.py](../src/evs_model/data.py) | `clean_features()` validates inputs and maps missing codes; `split_respondents()` creates the fixed train/holdout split. |
| 3 | [models.py](../src/evs_model/models.py) | `SurveyEncoder` prepares features; `make_model()` constructs an estimator; `median_predictions()` turns probabilities into a point score. |
| 4 | [training.py](../src/evs_model/training.py) | `run_training()` coordinates fold-local preprocessing, tuning, model selection and saving. |
| 5 | [cli.py](../src/evs_model/cli.py) | `load_bundle()` loads the saved model; `predict_frame()` validates and predicts; `predict_main()` handles CSV files. |
| 6 | [metrics.py](../src/evs_model/metrics.py) | `scores()` calculates MAE and probability scores. |
| 7 | [inference.py](../src/evs_model/inference.py) | `run_inference()` calculates weighted descriptive group estimates and intervals. This is separate from predictive training. |

Random forest and histogram gradient boosting use scikit-learn estimators.
The ordinal model is implemented in `OrdinalLogit` and optimized with SciPy.
All three use the project's preprocessing and evaluation code. The baseline
uses the empirical training distribution.

For **prediction only**, start with `cli.py`; you do not need to understand the
training search before using the supplied model. The saved `.joblib` contains
the fitted encoder and estimator, plus metadata.

## Assignment → calculation → result

| Course part | Main calculation | Results and report builder |
|---|---|---|
| Define | [evs_profile/](../src/evs_profile/): dataset construction and profiling | Original sources in [01_define/report/](../01_define/report/); profiler entry [profile_dataset.py](../scripts/profile_dataset.py). |
| Develop I-II | [training.py](../src/evs_model/training.py), [inference.py](../src/evs_model/inference.py), [audit_analysis.py](../src/evs_model/audit_analysis.py) | [02_develop/results/](../02_develop/results/) → [build_develop_reports.py](../scripts/build_develop_reports.py) |
| Develop III | [cli.py](../src/evs_model/cli.py), [pyproject.toml](../pyproject.toml), [test workflow](../.github/workflows/tests.yml) | Saved model, example notebook and package; third PDF uses the same Develop report builder. |
| Assure I | [backtesting.py](../src/evs_assure/backtesting.py), [statistics.py](../src/evs_assure/statistics.py) | [03_assure/results/](../03_assure/results/) → [build_assure_reports.py](../scripts/build_assure_reports.py) |
| Assure II | [uncertainty/analysis.py](../src/evs_assure/uncertainty/analysis.py) coordinates; [calibration.py](../src/evs_assure/uncertainty/calibration.py) calculates calibration/ranges | [results/part2/](../03_assure/results/part2/) → [build_assure_uncertainty_report.py](../scripts/build_assure_uncertainty_report.py) |
| Assure III | [stress/analysis.py](../src/evs_assure/stress/analysis.py) coordinates; [diagnostics.py](../src/evs_assure/stress/diagnostics.py) checks support/scenarios | [results/part3/](../03_assure/results/part3/) → [build_assure_stress_report.py](../scripts/build_assure_stress_report.py) |

The small `scripts/run_assure_*.py` files are entry points. Follow their imports
into `src/evs_assure/` for the actual calculations. Report-building scripts turn
saved numbers into text, tables and figures; they do not train models.

In `build_develop_reports.py`, `part_one()`, `part_two()` and `part_three()`
assemble each report. `render()` writes the PDF and Markdown; `figures()` draws
the current CV curve from `02_develop/results/trials.json`. The archive is not
rewritten by this script.

## Recognise the file types

| Type | Meaning here |
|---|---|
| `.py` | Python implementation or command |
| `.csv` / `.json` in `results/` | Saved aggregate analysis results and settings |
| `.joblib` | Saved trained model; load the supplied trusted artifact |
| `.parquet` | Locally generated survey table |
| `.npz` in `local/` | Private arrays of respondent-level outcomes/predictions |
| `.md` / `.tex` | Readable documentation or report source |
| `.pdf` | Finished report |
| `.sha256` | Expected checksum used to detect changed inputs |

The checksum guards preserve the link between frozen models, inputs and results.
See the [reproduction guide](REPRODUCING.md) before changing files or starting a
new analysis. Reading code, running synthetic tests and trying the demo do not
require changing those frozen files.
