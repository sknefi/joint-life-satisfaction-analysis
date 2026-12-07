# Assure: backtesting and uncertainty

The test protocol is in `protocol/part1_plan.md` and the executable rules in
`protocol/part1_plan.json`. They were fixed before final-test evaluation.
Registration is a local timestamped SHA-256 receipt, not a Git commit or
independent third-party registration; the student requested no commits or pushes.

## Run locally

Use Python **3.12.14**, matching the frozen model environment. From the project root:

```bash
make assure-setup
make assure-check
make assure-seal
make assure-backtest
make assure-verify
make assure-report
```

The raw survey is not distributed. Follow `data/README.md` and run `make data`
if `data/processed/evs_v5_0.parquet` is absent. Its checksum must match the protocol.
For an already prepared environment, skip `assure-setup`. The existing `.venv`
and all Define/Develop artifacts are preserved.

## What the commands do

- `assure-check`: run existing and new tests using synthetic data only.
- `assure-seal`: validate model/source/reference checksums and write a local
  receipt **before** reading respondent labels or computing test predictions.
- `assure-backtest`: evaluate the four frozen candidates. It never fits models,
  changes hyperparameters or recalibrates probabilities.
- `assure-verify`: independently verify metrics and complete the planned
  candidate-country intervals from saved predictions, without reading the survey.
- `assure-report`: create Part I PDF, readable Markdown and a figure from saved
  aggregate results only. It never accesses respondent data.

A completed evaluation is sealed. Repeating `assure-backtest` reuses its saved
results after checksum checks; it does not compute new predictions. A changed
identity or incomplete evaluation stops with an error. For an independently
requested reproduction, use a separate checkout with the same frozen protocol,
data and versions; numeric results are deterministic, timestamps are not.

## Files

- `frozen/`: original Python 3.12 baseline and challenger fits. The champion is
  the existing `models/evs_v0_1_0.joblib`; no production model is replaced.
- `results/`: aggregate metrics, subgroup errors, test register and diagnostics.
- `local/`: ignored respondent IDs, outcome/probability arrays and run receipts.
  Do not commit or distribute these respondent-level files.
- `figures/`: aggregate charts.
- `report/`: generated English report text.
- `output/`: final English PDF.

The primary test is 10,079 new respondents from the 30 training-country contexts.
The secondary test is 9,296 respondents from six entirely held-out countries.
The public predictor still rejects unsupported countries; transfer scoring is an
internal research diagnostic. All decisions and limits follow the frozen plan.

Metric bootstrap intervals condition on fixed countries and assume iid rows
within country; national PSU/strata data are unavailable. They are approximate.
Bias and Mincer-Zarnowitz use expected numeric scores as auxiliary diagnostics;
primary point predictions and MAE retain the ordinal-distribution median.
Inference checks use training data only. Causal employment effects remain
unidentified and are not replaced with descriptive gaps.

### Part I decision

The primary frozen boosting model has MAE 1.229 (22.58% improvement over the
median baseline). Its MAE gains over forest and ordinal are statistically
supported but below the declared 0.05-point practical margin. The subgroup gate
is red, especially in Georgia and Albania. Keep it as a bounded historical
research reference; unrestricted subgroup use is not signed off. Mean-score
calibration also shows a significant auxiliary MZ discrepancy. No model was
retrained or automatically replaced. No later-wave validation is claimed.

## Part II: uncertainty

Part II uses the frozen boosting probabilities saved by Part I. It does not
load, fit or recalibrate an estimator, read the source survey, or create new
holdout predictions. It follows up a completed test rather than claiming a new
independent evaluation.

From the project root, after preparing `.venv-assure`:

```bash
make assure-check
make assure-uncertainty
make assure-uncertainty-report
```

`assure-uncertainty` needs both private prediction archives from Part I:
`local/same_country_test_predictions.npz` and `local/country_test_predictions.npz`.
If reproducing from a new checkout, first follow the Part I instructions above.
Do not upload these archives: they contain respondent-level information.
`assure-uncertainty-report` uses only public aggregates and can rebuild the
one-page PDF without survey records or the private archives.

### How to read the results

- **Calibration:** when the model predicts 80%, about 80% of similar cases should
  have that outcome. Ten fixed bins compare the probability of satisfaction 7-10
  with observed answers. The chart shows bins with at least 30 cases. ECE, the
  weighted absolute calibration gap, uses every nonempty bin. It is descriptive
  and depends on binning and sample size; no new pass/fail threshold is imposed.
- **All ten answers:** one-vs-rest calibration tables also check each score 1-10.
  Macro ECE is the arithmetic mean of their ten ECEs, not an individual guarantee.
- **Prediction range:** the 5th and 95th percentiles cover one possible answer,
  not a mean. We report actual coverage, upper-minus-lower span, and model mass.
  Discrete scores can make nominal 90% ranges conservative; they are not conformal
  intervals and have no guaranteed coverage. They are never widened after testing.
- **Confidence intervals:** 2,000 paired within-country row-bootstrap resamples
  estimate uncertainty in evaluation summaries, conditional on the fitted model.
  These are approximate, pointwise 95% intervals, not simultaneous bands or
  uncertainty in learned model parameters. Countries keep their original sizes;
  missing survey PSUs/strata and hidden dependence are not accounted for.
- **Scope:** primary and transfer tests stay separate. Georgia and Albania were
  selected after Part I's errors, so their follow-up is exploratory. Other models
  are compared on the same primary cases through differences in median forecasts.
  Training-only descriptive gap intervals are carried forward unchanged; the
  causal employment effect is still unidentified.

### Part II files and reproducibility

- `protocol/part2_plan.json` and `.sha256`: rules and input checksums fixed before
  the new calibration calculations; this is a Part I follow-up protocol.
- `src/evs_assure/uncertainty/`: calibration, prediction ranges and bootstrap code.
  Kept in a separate subpackage so Part I's sealed evaluation identity is unchanged.
- `results/part2/`: summary, high-satisfaction reliability bins, all ten class/bin
  tables, challenger disagreement, provenance manifest and report checks.
- `figures/part2_probability_calibration.png`: two separate reliability panels.
- `report/model_assurance_report_part_2.md`: readable report source.
- `output/filip_karika_model_assurance_report_part_2.pdf`: one-page English report.

The runner checks protocol, input and environment hashes before reading arrays.
A repeated run with identical inputs reuses verified aggregates; changed inputs,
code or completed results cause an error rather than silently replacing findings.
Synthetic tests cover bins (including empty/sparse bins), ranges, repeatability,
saved-output reuse and rejection of altered inputs/results.

### Part II finding

On the primary test, high-satisfaction ECE is 1.58 percentage points. The nominal
90% range covers 96.49% of answers, but spans 5.31 satisfaction points on average;
its average model mass is 96.02%. Broad ranges are a useful warning about limited
individual precision. Georgia and Albania have larger calibration gaps; their
small samples add uncertainty. Keep the model and the use restrictions from Part I.
