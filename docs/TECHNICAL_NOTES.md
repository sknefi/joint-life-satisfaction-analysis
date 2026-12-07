# Technical notes and original analysis details

[Start here](../README.md) · [Code guide](CODE_GUIDE.md) · [Reproduction steps](REPRODUCING.md)

## Study and scope

Research question: which demographic, socioeconomic and social characteristics
are associated with life satisfaction among EVS respondents, and how stable
are those relationships across participating countries?

The source is Joint EVS/WVS 2017-2022, ZA7505 v5.0.0. Analysis selects EVS
(`study == 1`), with fieldwork in 2017-2021: 59,438 respondents in 36 countries.
The response `A170` is ordinal life satisfaction from 1 to 10. The immutable
joint CSV remains the source of truth. This project does not identify causal
effects.

The original CSV is about 104.3 MiB; CSV-equivalent EVS rows are about 40.4 MiB.
The generated EVS Parquet is about 3.8 MiB with Zstandard compression. Its builder
removes the five `_WVS7` fields, checks 59,438 rows and 226 columns, preserves
documented negative missing codes, and saves source hashes and transformations
in provenance metadata. See [data/README.md](../data/README.md) for exact source
checksums, access and the official codebook location.

## Prediction and model selection

The supplied champion is histogram gradient boosting, trained on **34,740**
cases in 30 countries. Five-fold training-only CV MAEs were baseline **1.565**,
ordinal **1.255**, random forest **1.250** and boosting **1.225**. Production
validation on 5,007 cases gave boosting MAE **1.213** after selection was frozen.
These are Develop results, separate from the subsequent Assure tests.

Primary predictors exclude happiness. Adding happiness as a near-proxy gives CV
MAE **1.102**; demographic/economic inputs give **1.447** under the fixed
selected-family configuration. The strictly demographic model (sex, age,
education and country) gives **1.470**. These sensitivity checks do not replace
or separately retune the frozen champion.

Point predictions are the lower median of the ten-class distribution, matching
absolute-error loss. MAE is the main metric; log loss, RPS, Brier and calibration
add probability diagnostics. Prediction training is unweighted; survey weights
are used in the separate descriptive population analysis.

The custom ordinal estimator uses the all-threshold logistic objective, analytic
gradients, L2 regularization and ordered cutpoint constraints with SciPy's
L-BFGS-B optimizer. It is not categorical ordered-logit maximum likelihood.
Tests check the gradient numerically. Encoder fitting, imputation and scaling
occur inside training folds. Grouped CV is a secondary diagnostic, not a nested
unbiased estimate after hyperparameter selection.

The squared-versus-Huber audit compares actual optimization losses on the same
numeric linear function class and original training folds. Huber delta=1 is
fixed. This and the three-seed checks neither reselect the model nor retune on
production validation. Detailed trial/configuration/optimizer results remain in
[02_develop/results/](../02_develop/results/).

## Descriptive inference and Define continuity

See the explicit [Define-to-Develop crosswalk](../02_develop/DEFINE_TO_DEVELOP.md).
The original 36-country source scope is preserved. Fitted inference is narrowed
to the **30 training countries** and **34,740 training cases**. Year and interview
mode were candidate features, not mandatory primary predictors.

Weighted ratios correct the known country-by-outcome training retention
probabilities using `gwght / pi`; rounding gives retention probabilities of
about 0.5-0.7. Training high-satisfaction proportions are **72.57%** unweighted,
**71.18%** with equal-country-size scaling and **67.14%** with population scaling.
These different weights answer different population questions. Older v0.1.0
full-sample descriptions are superseded in Develop.

High/low-income and paid-work/unemployment differences are associations.
Intervals use an approximate within-country respondent bootstrap, not the full
complex-survey design. Income missingness, measurement and selection may still
bias interpretation. Full 1-10 distributions, weighted medians, thresholds 7 and
8 and country-level out-of-fold calibration are saved. The income/employment
contrast directions persist across the threshold and median checks; sizes differ.

The causal effect of obtaining employment, its standard error and its interval
remain unavailable. Cross-sectional data do not identify that intervention.
Descriptive gaps do not substitute for a causal estimate.

## Assure conclusions

The fixed primary test has 10,079 new respondents from the 30 training-country
contexts; the secondary transfer test has 9,296 respondents from six entirely
held-out countries. Develop did not evaluate these final tests.

- **Part I:** boosting MAE is 1.229, a 22.58% improvement over the median baseline.
  Gains over forest/ordinal are statistically supported but below the declared
  0.05-point practical margin. Georgia/Albania are weak groups; an auxiliary
  numeric-mean calibration test also detects a discrepancy.
- **Part II:** primary high-satisfaction ECE is 1.58 percentage points. Nominal
  90% ranges cover 96.49% of answers but span 5.31 points on average. Broad ranges
  limit individual precision; the classifier probabilities and ranges have no
  individual coverage guarantee.
- **Part III:** an invented Czech economic-stress profile changes the median
  from 8 to 7, but its country/employment/income cell has only three training
  respondents. Unseen-country diagnostics are unsupported; the public API refuses
  those countries. Invalid inputs are rejected, while missing income is accepted.

Keep the model as a bounded historical research reference. No unrestricted
subgroup sign-off, later-wave validation or causal employment interpretation is
claimed. The [Assure guide](../03_assure/README.md) explains the exact uncertainty
methods, tests, limitations and per-part files.

## Profiling commands

These original commands require the survey and the existing `.venv/` workflow:

```bash
make setup
make data
make profile
make report
make profile-all
```

Plain `make` still runs `profile`; it is not the data-free demo. The profiler
entry point is [profile_dataset.py](../scripts/profile_dataset.py), with its
implementation in [src/evs_profile/](../src/evs_profile/). Its `--study` option
accepts `EVS` (default), `WVS` or `all`.

The profile covers dimensions and resource use; country/year/mode structure;
targets, predictors and statistical types; missingness, support, duplicate IDs
and top coding; weights, leakage, dependence, measurement and distribution-shift
considerations. `make report` saves a generated starting point for the report;
variable meanings and survey-design claims still rely on the official codebook.

## Package, tests and hand-in

Package version **0.1.2** contains the audited analysis/reports and retains the
original **v0.1.0 model**. The project is installable with pip from the checkout;
it is not published on PyPI. The wheel contains code; the model, examples,
notebook, documentation and results accompany it as separate project files.

| File | Purpose |
|---|---|
| [requirements-assure-lock.txt](../requirements-assure-lock.txt) | Recommended review environment: model, tests, Assure and report tools |
| [requirements-model-lock.txt](../requirements-model-lock.txt) | Smaller prediction/test environment |
| [requirements-lock.txt](../requirements-lock.txt) | Full analysis and notebook/development environment |

The saved model metadata also records the fitted dependency versions.

GitHub Actions runs synthetic tests and the saved-model example without
downloading survey data or retraining. The saved model is checked against 120
synthetic reference predictions by [verify_production.py](../scripts/verify_production.py).
That script also writes production-check results, so use a separate working
copy when reproducing it. The notebook is an executed prediction walkthrough;
the full environment adds tools to run it interactively.

[Develop requirement coverage](../02_develop/SUBJECT_COMPLIANCE.md) and
[Assure requirement coverage](../03_assure/SUBJECT_COMPLIANCE.md) link the
assignments to their evidence. The submission builder includes public guides,
code, models, reports and a wheel while excluding raw/respondent data, local
checkpoints, environments and Git history. Private GitHub access or an extracted
submission ZIP is needed to review project files.
