# Assure Part I: frozen-model backtesting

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
