# Semester project: EVS life satisfaction analysis

This repository supports a university Data Science project using the Joint EVS/WVS 2017-2022 Dataset, Version 5.0.0. Work is organized into four course stages: Define, Develop, Assure, and Operate. Define and Develop include implemented analysis and PDF reports. Assure Parts I-III add frozen-model backtesting, uncertainty and stress checks; Operate remains a subsequent stage.

The project uses the EVS portion of the joint file, with fieldwork during 2017-2021, as its primary analytical sample. The current research question is:

> Which demographic, socioeconomic, and social characteristics are associated with life satisfaction among EVS respondents, and how stable are these relationships across participating countries?

The response variable is `A170`, satisfaction with life, on the ordinal 1-10 scale. EVS is selected using `study == 1`; the joint raw CSV remains unchanged. The EVS subset contains 59,438 respondents from 36 countries. Develop compares predictive models and estimates weighted descriptive associations. It does not identify causal effects.

## Get the project

Clone the repository and enter its folder:

```bash
git clone https://github.com/sknefi/joint-life-satisfaction-analysis.git
cd joint-life-satisfaction-analysis
```

The repository is private, so cloning requires access. Alternatively, extract
the submitted ZIP and open a terminal in the extracted project folder, where
`README.md` and `models/` are located. The ZIP works without a GitHub account.

## Choose what to run

| I want to... | Do I need the survey dataset? | Follow |
|---|---|---|
| Try the saved model on example or new profiles | No | Quickstart below |
| Repeat training, statistical analysis and report generation | Yes | Full analysis reproduction below |

### What is included?

| Content | Repository / submission ZIP | Python wheel (`.whl`) |
|---|---|---|
| Python code and installed commands | Yes | Yes |
| Trained model and metadata | Yes, in `models/` | No; keep them separately |
| Develop PDFs, documentation, notebook and tests | Yes | No |
| Invented example profiles | Yes, in `examples/` | No |
| Original survey dataset | No; obtain it separately | No |
| Generated Parquet dataset | No; create it with `make data` | No |

Cloning downloads the project files. Installing the Python package makes its
code and commands available in your Python environment. The submission ZIP
also includes a wheel in `release/`; the quickstart installs directly from the
project folder, so using the wheel is optional. Nothing is hosted online.

## Quickstart: use the released model without the survey data

Use Python **3.12** for the tested release environment. These commands are for
macOS/Linux. Run them from the project folder:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-model-lock.txt
python -m pip install --no-deps .
evs-predict --input examples/respondents.csv --output predictions.csv
```

Expected terminal message:

```text
Predicted 3 respondents; saved predictions.csv
```

Open `predictions.csv` in the project folder. It contains one row per input
profile, in the same order. The example results, rounded, are:

| Example row | Predicted score | Probability of scores 7-10 |
|---|---|---|
| 1 | 8 | 0.8475 (84.75%) |
| 2 | 6 | 0.4484 (44.84%) |
| 3 | 9 | 0.9447 (94.47%) |

The file also contains `p_1` through `p_10`, the probabilities of each score.
To predict your own profiles, replace the input path; use the columns and codes
listed under Prediction contract below. You do not need to retrain the model.

Optional: run the automated tests in the same environment:

```bash
python -m unittest discover -s tests -p 'test_*.py'
```

`examples/respondents.csv` contains invented profiles. The package and example
do not require raw survey data. `notebooks/quickstart.ipynb` provides an executed
walkthrough; install `.[dev]` to run it interactively. If working outside the
repository root, pass `--model /path/to/models/evs_v0_1_0.joblib`.

The wheel installs the code; the versioned model and its metadata are separate
files in `models/`. Their exact fitted dependency versions are recorded in
`requirements-model-lock.txt`. `requirements-lock.txt` additionally freezes the
full report/notebook authoring environment. No service is hosted or deployed.

### Prediction contract

Required CSV headers are:

```text
X001,X003,X025R,X028,X047E_EVS5,A009,A165,A173,cntry_AN
```

Use the official codebook: sex 1-2, age 18-82, education 1-3, employment 1-8,
income decile 1-10, health 1-5, trust 1-2, control 1-10, and the country label.
Age 82 means **82 or older**. Blank values and documented codes -1 through -5
are handled as missing; country is mandatory. The command rejects unknown
countries, out-of-support/fractional categories, non-numeric codes, extra fields,
and target/administrative fields. It validates the entire file before atomically
replacing the requested output, and refuses to overwrite the input file.

Output columns are `predicted_score` (median of the predicted distribution),
`probability_high_7_10`, and `p_1` through `p_10`. A probability distribution is
not an individual confidence interval. Changing employment or income in a
profile does not estimate the causal effect of changing that circumstance.

Supported historical country contexts are AL, AM, AZ, BA, BG, BY, CH, CZ, DE, DK,
EE, ES, FI, GE, HR, HU, IS, IT, LV, ME, NL, NO, PL, PT, RO, RU, SE, SI, SK, UA.
AT, FR, GB, LT, MK and RS are held out for the future country-transfer test.
Later periods, new countries and different questionnaires require validation.

## Develop results and reproduction

Package release **v0.1.2** strengthens the subject audit while retaining the unchanged v0.1.0 Part II model.

The frozen choice is histogram gradient boosting, trained on **34,740** cases.
Five-fold **training-only** CV MAEs are baseline **1.565**, ordinal **1.255**,
random forest **1.250**, and boosting **1.225**. The 5,007-case production
validation gives boosting MAE **1.213** after selection was frozen. These are
not final Assure test results. Develop reserved 10,079 same-country and 9,296
held-out-country cases; Assure Part I now evaluates them as described below.

Primary predictors exclude happiness. Adding that near-proxy gives CV MAE
1.102; using only demographic/economic inputs gives 1.447 with the frozen
selected-family configuration. This sensitivity is not separately retuned.

The audited Part II inferential question is narrowed from 36 to **30 training
countries**, so all fitted approaches use training data only. Only the 34,740
training cases enter the weighted ratios. We correct their known country x
outcome split-selection probabilities (0.5-0.7 due to rounding) using `gwght/pi`.
Training-sample high-satisfaction proportions are 72.57% unweighted,
71.18% with equal-country-size scaling, and
67.14% with population-size scaling. The
high-minus-low income and paid-work-minus-unemployed gaps are **associations**.
Intervals use an approximate within-country respondent bootstrap, not a full
complex-survey design. See the reports and model card for limitations.

### Full analysis reproduction: requires the survey dataset

Skip this section if you only want to use the saved model. For the full analysis,
obtain the official source files as described in [`data/README.md`](data/README.md).
Save the original CSV as `data/raw/evs_wvs_dataset.csv`. It is not included in the
repository, wheel or submission ZIP. `make data` creates the Parquet locally.

From the project folder, create or activate the environment, install the full
requirements, then run the analysis in this order:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip install --no-deps -e .
make data
make train
make inference
make audit-supplements
make define-continuity
make verify-production
make develop-reports
make package
```

`make setup` performs the full installation. You can select another interpreter
with `make PYTHON=/path/to/venv/bin/python ...`; the default is `.venv/bin/python`.
Training caps numerical threads and uses four independent fold workers.

- `02_develop/report/`: generated readable report sources.
- `02_develop/output/`: the three reviewed PDFs, included in Git.
- `02_develop/results/`: aggregate trials, coefficients, diagnostics and inference.
- `02_develop/local/`: ignored respondent split IDs, fold predictions and checkpoints.
- `models/`: the selected model, metadata and model card.

Training checkpoints are keyed by source, code, versions and configuration.
An unchanged rerun reuses fold results. If code/source identity changes, move
the existing `02_develop/local/` aside before starting a fresh run; the command
refuses to silently mix incompatible checkpoints. The audited inferential analysis
uses the training partition only and makes no population claim for the six
held-out countries. Older v0.1.0 full-sample descriptions are superseded in Develop. The primary prediction target is an unweighted EVS-style respondent;
survey weights are used in the separate population-inference analysis.

The custom ordinal estimator implements the all-threshold logistic objective
with analytic gradients and ordered cutpoint constraints, retaining optimizer
diagnostics. It is not categorical ordered-logit maximum likelihood. The
gradient is checked numerically in the tests. All encodings and imputation are
fit inside each validation fold. Grouped CV is a secondary diagnostic, not a
nested estimate after hyperparameter selection.

GitHub Actions runs the installed package tests on synthetic fixtures and the
released example; it does not download the survey or retrain on private data.
Tag `v0.1.0` identifies the original frozen model; `v0.1.2` is the audited package/report and Define-continuity revision. The code is installable
with pip from the repository; it is not published to PyPI.

## Data and documentation

| File | Description | Original source |
|---|---|---|
| `data/raw/evs_wvs_dataset.csv` | EVS/WVS Joint v5.0 CSV dataset | [World Values Survey: Joint EVS/WVS 2017-2022](https://www.worldvaluessurvey.org/WVSEVSjoint2017.jsp) |
| `docs/ZA7505_cdb.pdf` | EVS/WVS Joint v5.0 variable report/codebook | [World Values Survey: Joint EVS/WVS 2017-2022](https://www.worldvaluessurvey.org/WVSEVSjoint2017.jsp) |
| `01_define/subject/` | Problem Definition Report assignment briefs (Parts I and II) | [VSE Moodle](https://moodle.vse.cz/mod/folder/view.php?id=857464) |
| `02_develop/subject/` | Model Development Report assignment briefs (Parts I-III) | [VSE Moodle](https://moodle.vse.cz/mod/folder/view.php?id=857464) |

The accompanying `info.txt` files identify the downloaded source files and their origins.

Treat everything under `data/raw/` as immutable source data. Analysis code must read the CSV without modifying or replacing it. In particular, the official negative missing-value codes must not be overwritten in the raw file.

The joint CSV remains the only source of truth. `make data` creates an EVS-only Parquet file as a reproducible, disposable analytical artifact rather than an independently maintained dataset. The profile reports the original joint CSV size (104.3 MiB), the CSV-equivalent size of its EVS rows (40.4 MiB), and the actual generated Parquet size (currently 3.8 MiB with Zstandard compression).

## Project structure

```text
.
├── README.md                     # Start here
├── Makefile                      # Short commands for project tasks
├── pyproject.toml                # Package and installed command definitions
├── requirements-model-lock.txt   # Dependencies for prediction and tests
├── requirements-lock.txt         # Full analysis/report dependencies
├── 01_define/
│   ├── subject/                  # Assignment briefs, downloaded locally
│   ├── report/                   # Define sources
│   └── output/                   # Define PDFs, kept locally
├── 02_develop/
│   ├── subject/                  # Assignment briefs, downloaded locally
│   ├── report/                   # Generated report text
│   ├── results/                  # Aggregate analysis results
│   ├── local/                    # Local checkpoints; not distributed
│   └── output/                   # Three Develop PDFs
├── 03_assure/                    # Frozen backtesting, uncertainty and stress checks
├── 04_operate/                   # Future operation stage
├── data/
│   ├── raw/                      # Original dataset; obtain separately
│   └── processed/                # Generated Parquet; not distributed
├── docs/                         # Official codebook; obtain separately
├── src/
│   ├── evs_profile/              # Data reading, preparation and profiling
│   └── evs_model/                # Models, training, statistics and prediction
├── scripts/                      # Report, verification and packaging scripts
├── models/                       # Trained model, metadata and model card
├── examples/                     # Invented profiles and reference predictions
├── notebooks/                    # Quickstart walkthrough
├── tests/                        # Automated tests
└── .github/workflows/            # GitHub Actions test workflow
```

`scripts/profile_dataset.py` is only the command-line entry point. The implementation is separated by responsibility:

- `config.py` contains documented codes, country names, and variable definitions;
- `dataset.py` builds and validates the reproducible EVS Parquet artifact;
- `reader.py` streams the immutable CSV and applies the EVS/WVS filter;
- `statistics.py` contains reusable calculations and validation helpers;
- `report.py` renders the Markdown profile;
- `tests/` verifies study filtering and the core calculations.

## Setup

Create the local virtual environment:

```bash
make setup
```

The setup installs the pinned full environment and this local package. The `.venv/` directory is local and excluded from version control. For prediction and tests only, the smaller quickstart installation above is sufficient.

Activating the environment is optional when using `make`. To run Python commands directly, activate it with:

```bash
source .venv/bin/activate
```

## Generate the data profile

Build the reproducible EVS Parquet dataset:

```bash
make data
```

This reads the immutable joint CSV, selects `study == 1`, drops the five `_WVS7` columns, validates 59,438 rows and 226 columns, preserves the documented negative missing codes, and writes:

```text
data/processed/evs_v5_0.parquet
data/processed/evs_v5_0.metadata.json
```

Both files are generated artifacts excluded from Git. The metadata manifest and Parquet schema contain the source CSV SHA-256 hash and transformation details.

Print the EVS-focused report-ready profile in the terminal:

```bash
make
```

The explicit equivalent is:

```bash
make profile
```

Print the EVS profile and save it to `01_define/report/data_profile_evs.md`:

```bash
make report
```

Other useful commands are:

```bash
make profile-all  # Profile the complete joint EVS/WVS dataset for comparison
make data         # Rebuild the validated EVS Parquet dataset
make test         # Run unit tests
make check        # Compile all modules and run unit tests
make help         # List all Makefile commands
```

The Python script can also be run directly:

```bash
python scripts/profile_dataset.py --study EVS
python scripts/profile_dataset.py --study EVS --output 01_define/report/data_profile_evs.md
python scripts/profile_dataset.py --study all
```

`EVS` is the default value of `--study`, so it may be omitted. `WVS` is also accepted when a WVS-only comparison is needed.

## Profile contents

The generated profile covers the information needed for the assignment, including:

- source and EVS-subset sizes (`n`, `p`, on-disk MiB, and memory baseline) and computational profile;
- respondent, country, survey, year, and collection-mode structure;
- candidate target and predictor definitions and statistical types;
- the distribution of `A170`;
- official missing codes and variable-level missingness;
- source-specific EVS5/WVS7 variables, including the use of `X047E_EVS5` and exclusion of `X047_WVS7` in the EVS analysis;
- duplicate-ID, documented-support, and top-coding checks;
- survey-weight summaries;
- dependence, leakage, selection-bias, and distribution-shift considerations;
- measurement error, expected signal and noise, and initial modelling intuition;
- assignment constraints and a shortlist of potentially useful figures.

The generated text is a reproducible starting point for the report. Claims about survey design, variable meanings, and coding should still cite the official codebook.

## Audited hand-in and release kit

`02_develop/SUBJECT_COMPLIANCE.md` maps each requirement to concrete evidence and
records the remaining external checks. `make submission` builds a ZIP with the
three PDFs, code, synthetic saved reference cases, model, executed notebook,
checksums and pip-installable wheel. It excludes survey records, local split IDs,
Git history and environments. Give this ZIP to the teacher alongside the PDFs
if the private repository is not accessible; no GitHub login is required to use
the extracted kit. Run commands from the extracted repository root.

The squared-versus-Huber comparison is an explicitly labelled audit supplement
on the same numeric linear function class and the original training folds. It
changes the actual optimization loss, not just the scoring metric. Huber delta=1
is fixed for robustness; this supplement and three-seed checks do not reselect
the production model or reopen its validation for tuning.

`evs-predict` and `scripts/verify_production.py` now compare the released artifact
with 120 saved synthetic reference predictions and run without raw data or local
training checkpoints. The reference files originated from the unchanged Part II
model. The product does not claim individual interval coverage.

The causal intervention remains unidentified. Its estimate and standard error
are explicitly N/A; descriptive employment gaps are not causal substitutes.

GitHub Actions workflow is supplied and the same checks pass locally. Its remote
run result has not been authenticated/verified in this session. A Git tag is
provided; the standalone release kit supplies the installable artifact without
requiring a separately created GitHub Releases page. Moodle submission/deadline
and the teacher's access must be confirmed by the student.

## Continuity with Define

See `02_develop/DEFINE_TO_DEVELOP.md` for the explicit original-to-current
crosswalk. The 36-country source scope is unchanged, while fitted inference is
explicitly narrowed to the 30 training countries. Year and interview mode were
candidates, not mandatory predictors, and are omitted from the primary model.
The strictly demographic benchmark (sex/age/education plus country) has CV MAE
1.470; the separate demographic/economic model remains at 1.447.

Full 1-10 distributions, weighted medians, thresholds 7 and 8, and country-level
training OOF calibration are saved as aggregate diagnostics. Both reported
income/employment contrast directions persist under the alternate threshold and
median, although gap sizes differ. Final tests were not evaluated in Develop; see Assure Part I below for their
subsequent evaluation. Later-wave validation remains future work.

## Assure Part I: backtesting

The frozen-model evaluation is documented in [03_assure/README.md](03_assure/README.md).
It uses a separate Python 3.12.14 environment and does not change the Develop
model or reports. Run `make assure-setup`, `make assure-check`, `make assure-seal`,
`make assure-backtest`, `make assure-verify`, then `make assure-report` from the project root.
The survey data are required for backtesting, but not for synthetic tests or
rendering the report from saved aggregate results. The fixed plan, original
challengers, aggregate results and PDF are under `03_assure/`. Respondent-level
predictions and local run receipts stay in ignored `03_assure/local/`.
The protocol is registered locally before evaluation; no Git commit or push
is performed. Parts II and III follow below.

### Part I decision

The primary frozen boosting model has MAE 1.229 (22.58% improvement over the
median baseline). Its MAE gains over forest and ordinal are statistically
supported but below the declared 0.05-point practical margin. The subgroup gate
is red, especially in Georgia and Albania. Keep it as a bounded historical
research reference; unrestricted subgroup use is not signed off. Mean-score
calibration also shows a significant auxiliary MZ discrepancy. No model was
retrained or automatically replaced. No later-wave validation is claimed.

## Assure Part II: uncertainty

The model gives probabilities for scores 1-10, not just one predicted score.
Part II checks whether these probabilities match observed answers, and how
often the actual answer lies inside the model's nominal 90% prediction range.
It uses the saved Part I predictions; it never fits or changes the model.

```bash
make assure-uncertainty
make assure-uncertainty-report
```

Use the same `.venv-assure` environment as Part I. The first command requires
the private prediction files already created by `make assure-backtest` in
`03_assure/local/`. They are not included in Git or the submission ZIP.
The second command needs only the public aggregate results, so the teacher can
rebuild the PDF without downloading respondent data.

The one-page PDF is in `03_assure/output/`; calibration tables and range-coverage
results are in `03_assure/results/part2/`. Full method and input requirements are
in [03_assure/README.md](03_assure/README.md). A prediction range covers one
person's answer, not the population mean, and does not guarantee that person's
outcome. The broad ranges and weaker Georgia/Albania results preserve the
research-use limits from Part I.

## Assure Part III: stress

Part III asks where the frozen model stops being trustworthy. It records the
original training ranges/categories, compares an invented Czech respondent
before and after a hypothetical change to unemployment and lower household
income, and checks missing or invalid inputs. A separate Austrian profile is
outside the training countries: its internal prediction is shown for diagnosis
only, while the public API still rejects it.

```bash
make assure-stress
make assure-stress-report
```

Use the same `.venv-assure` environment. The first command requires
`data/processed/evs_v5_0.parquet`, the original private split manifest
`02_develop/local/split_manifest.csv`, and the frozen model. It selects only the
original training IDs and predictor columns, never test outcomes. In a new
checkout, follow the Part I setup/data instructions and run
`make assure-restore-split` if the private split manifest is absent. This optional
step reads A170 only to recreate the original stratified allocation, verifies its
exact checksum, and never trains or evaluates a model. Existing completed
analysis results are verified and reused.

The second command uses only public aggregates and invented profiles, so the
teacher can rebuild the one-page PDF without survey records. Results are in
`03_assure/results/part3/` and the PDF in `03_assure/output/`. No models are fitted,
no holdout accuracy is recomputed, and no existing report is replaced.

The economic scenario changes the point prediction from 8 to 7, but only three
Czech training respondents share its country/employment/income cell. This is
weak local overlap, not evidence of a causal job-loss effect. Missing income is
accepted by the existing model; manual review is recommended rather than
implemented as a new API warning. See [03_assure/README.md](03_assure/README.md)
for the exact checks, limitations and reproduction steps.
