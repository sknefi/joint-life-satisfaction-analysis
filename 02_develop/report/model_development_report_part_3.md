# Model Development Report - Part 3: A reusable research tool | Install, predict and verify

## 1. A saved model that another person can use

The product is an installable Python project for students and researchers. It predicts historical EVS-style life satisfaction from a new respondent's answers. Package v0.1.2 contains the <b>unchanged v0.1.0 boosting model and fitted preprocessing</b>. There is no website or deployment.

Repository: <link href='https://github.com/sknefi/joint-life-satisfaction-analysis' color='#168C8C'>https://github.com/sknefi/joint-life-satisfaction-analysis</link>. Private access is required; alternatively use the supplied ZIP. The model is in models/; a Python wheel installs the code only.

## 2. Install once, then try three invented profiles

Use Python <b>3.12.14</b> on macOS/Linux. Clone and enter the project, or extract the ZIP and skip the first two commands. The quickstart uses the dedicated .venv-assure environment; it needs no survey data.

```bash
git clone https://github.com/sknefi/joint-life-satisfaction-analysis.git
cd joint-life-satisfaction-analysis
make assure-setup
make demo
make assure-check
```

Expected demo message: <b>Predicted 3 respondents; saved examples/predictions.csv.</b> The scores are <b>8, 6 and 9</b>. Open the CSV to see probabilities as well.

```bash
.venv-assure/bin/evs-predict --input respondents.csv --output predictions.csv
```

<b>Complete instructions are in README.md:</b> installation, the input-code table, examples, tests, data download and CSV-to-Parquet conversion. docs/CODE_GUIDE.md maps the code; notebooks/quickstart.ipynb is an executed walkthrough. Raw data and Parquet are obtained/generated separately and excluded from the ZIP.

## 3. Clear input and output

Required CSV columns: <b>X001, X003, X025R, X028, X047E_EVS5, A009, A165, A173, cntry_AN</b>. Use survey codes, not currency amounts. Blank values and -1 to -5 are treated as missing; country is required and restricted to the 30 training countries. Age is 18-82, with 82 meaning 82+.

Output: predicted_score (distribution median), probability_high_7_10, and p_1 through p_10. The command rejects the target A170, administrative/extra columns, unsupported countries and invalid values. It validates the batch before replacing output and refuses to overwrite the input.

## 4. Evidence that it works

| Check | Result / meaning |

|---|---|

| Same model answers | 120 saved synthetic cases match; maximum probability difference 0. Class order, sums and installed-command round-trip checked. |

| Input and leakage tests | Synthetic tests pass for missingness, malformed codes, unknown countries, target exclusion, split isolation and fold-local preprocessing. |

| Installation and notebook | Clean installed-wheel check passed; example notebook executed. GitHub Actions workflow runs tests after code changes; local results are reported here. |

| Frozen production validation | 5,007 cases; MAE 1.213, log loss 1.711, RPS 0.0963. Opened after selection; never used to tune the winner. |

## 5. Limits and maintenance

Probabilities are model estimates, not guaranteed individual intervals or causal effects. Missing income is accepted without a new warning. Restrict use to historical EVS-style contexts; review missingness and country-level errors. New periods, countries or questionnaires need fresh validation before retraining/versioning. Final-test evaluation is documented separately in Assure.

Source: EVS/WVS, Joint EVS/WVS 2017-2022, ZA7505 v5.0.0, doi:10.4232/1.14320. Code, saved results and full instructions: <link href='https://github.com/sknefi/joint-life-satisfaction-analysis#readme' color='#168C8C'>project README</link> and 02_develop/results/.
