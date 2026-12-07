# Assure: requirement-to-evidence map

This covers Parts I/II. Part III is subsequent work. The original model,
Define/Develop reports, data and results remain unchanged.

| Assignment requirement | Evidence / qualification |
|---|---|
| Champion, challenger and naive benchmark frozen | Original boosting plus original ordinal/forest/baseline; SHA-256 manifest in protocol/part1_plan.json. No fitting calls in the evaluation. |
| Plan written before results, 5-8 tests, limits, actions and owner | Eight-test protocol, owner Filip Karika, fixed green/amber/red thresholds. Local receipt records protocol and evaluation-code hashes before test access. No Git commit/push was made as requested; local timing is not independently attested. |
| Honest cross-sectional holdouts | Original seed-42 same-country test n=10,079; secondary six-country test n=9,296. No retuning or post-test recalibration. |
| Error as a distribution, with uncertainty | metrics.csv, subgroups.csv, candidate_country_intervals.csv, errors_by_actual_score.csv and the country/outcome figure. Country intervals for all four candidates are supplied. |
| Definition metric and decision loss | Median-prediction MAE is both; log loss/RPS/Brier additionally assess probabilities. Secondary transfer ranking reversal is explicitly reported. |
| Training/CV versus test, skill | Training and selected five-fold CV shown beside test; existing production validation identified as previously opened. Baseline skill 22.58%. |
| Same-case comparison and multiple testing | Paired within-country bootstrap, 2,000 draws; centered two-sided p-values; Holm family includes two challenger comparisons and auxiliary MZ. Pointwise subgroup intervals are exploratory. |
| Practical meaning | Pre-specified 0.05 MAE margin = five absolute-error points per 100 cases. It is a research convention, not a financial/clinical utility estimate. Both challenger comparisons are amber despite statistical significance. |
| Residual and directional checks | Errors by observed outcome and group, numeric-expectation bias, auxiliary country-cluster CR1 MZ, and control+1 wrong-way fraction. Ljung-Box and rolling origins do not fit unordered cross-sectional respondents. |
| Inferential question | Preserve original 30-country training-only weighted estimates and approximate CIs; report weighting/missing-income sensitivity. Different pooling weights target different summaries and are not alternative estimates of one identical estimand. |
| Placebo and causal limitations | Training-only random-label weighted-gap check is explicitly a design/software placebo, not a causal negative control. Employment intervention, its CI/SE and hidden-confounding robustness value are N/A because the effect is not identified. No unsupported OLS/DML/IV agreement claim is made. |
| Feasible experimental sketch | Individual randomisation of employment-programme offers, baseline-unemployed adults 18-64, 12 months, A170 primary outcome, no peeking. ITT is the offer effect. |
| Decision | Champion retained only as a bounded research reference; T05 red flags Georgia/Albania. No unrestricted subgroup sign-off. T07 is near the threshold; MZ rejects exact mean calibration. Remediation requires Develop and fresh validation. |
| Short PDF plus reproducible code | Two PDF pages including tables and figure; scripts/run_assure_backtest.py, scripts/verify_assure.py, scripts/build_assure_reports.py and src/evs_assure/. |

## Uncertainty limitations

Metric intervals condition on fixed countries and iid resampling within country.
They are not full complex-survey design intervals. National PSUs/strata are not
available; hidden dependence may narrow intervals. MZ uses a separate approximate
30-country cluster-robust covariance and an auxiliary numeric-scale assumption.
Six transfer countries are insufficient for strong broad transportability claims.

## Evaluation and verification

The main evaluation was sealed once. Independent verification reads saved private
probabilities rather than reopening the source survey; it checks all metrics and
completes the already planned candidate-country intervals. It does not alter any
model, rule, test case, p-value or decision. Aggregate files are distributable;
respondent IDs, labels and probability arrays remain in ignored local/.

## Part II: Uncertainty

| Assignment requirement | Evidence / qualification |
|---|---|
| Show the champion's uncertainty | Frozen boosting score probabilities and inclusive 5th-95th percentile prediction ranges from saved Part I predictions; no fitting or recalibration. |
| Classifier probabilities checked on held-out data | Fixed ten-bin high-satisfaction reliability chart/ECE and all ten one-vs-rest class calibration tables. The completed Part I holdouts are reused transparently, not presented as a fresh independent test. |
| Say what an interval covers | Model-based nominal 90% range covers one ordinal answer, not a population mean. Its model mass can exceed 90% because scores are discrete; no conformal or guaranteed-coverage claim. |
| Check empirical coverage if possible | Actual coverage, 95% bootstrap interval, average range span and model mass for primary, transfer and exploratory GE/AL cases in results/part2/summary.csv. Main coverage 96.49%, mean span 5.31; broad ranges explicitly limit precision. |
| Optional model uncertainty | Same-case median forecast disagreement: boosting versus original forest/ordinal, without selecting a new champion. No refit/parameter-uncertainty claim. |
| Inferential or causal effect interval | Existing training-only high/low-income and paid/unemployed descriptive gap CIs carried forward unchanged. Causal employment effect and CI unavailable because not identified, not estimated as zero. |
| Short report | One English PDF page including one two-panel figure, a compact table and brief explanations. No administrative Git notes or timestamps in the visible report. |
| Reproduce the numbers | scripts/run_assure_uncertainty.py; src/evs_assure/uncertainty/; fixed protocol/part2_plan.json; aggregate input/output manifest. make assure-uncertainty-report rebuilds the PDF without private arrays. |
| Honest uncertainty limitations | 2,000 paired iid-within-country resamples; pointwise approximate intervals conditional on frozen model, no full survey-design or model-parameter uncertainty. ECE bin/sample dependence and post-Part-I subgroup selection stated. |

The new files do not change the frozen Part I evaluation code or existing
Define/Develop/Part I models, results, protocols, figures or PDFs.
