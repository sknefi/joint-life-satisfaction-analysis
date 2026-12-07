# Assure Part I: pre-test protocol

Date: 2026-12-06. Owner: Filip Karika. Status: specified before final-test evaluation.

Frozen champion: released v0.1.0 boosting. Challengers: original Python 3.12 ordinal and forest fits. Benchmark: original empirical baseline. No model is refitted or recalibrated. Frozen artifact hashes and all executable rules are in part1_plan.json.

Primary evaluation: 10,079 same-country test respondents. Secondary transfer evaluation: 9,296 respondents in AT, FR, GB, LT, MK, RS. Training 34,740; existing production validation 5,007; target-missing 316. Reuse the original seed-42 split; do not redraw it. This is cross-sectional evaluation, not time-series rolling-origin backtesting.

Primary decision loss: unweighted absolute error of the distribution median. Report log loss, normalised RPS and high-satisfaction Brier score too. Compare training loss, selected CV and existing production validation with final-test loss. Report rank reversals across losses.

Each model is evaluated on exactly the same people. Use 2,000 paired within-country respondent bootstrap samples, seed 42, for aggregate intervals and differences; 1,000 for subgroup intervals. Countries stay fixed. These approximate intervals assume conditionally iid respondents and do not account for unavailable PSU/strata information or generalise to arbitrary future countries.

Correct the family of two centered-bootstrap MAE comparisons and the auxiliary Mincer-Zarnowitz joint test with Holm at 0.05. Individual subgroup intervals are pointwise exploratory summaries; do not interpret them as multiplicity-controlled discoveries.

Eligible groups: country, recorded sex, age 18-29/30-44/45-59/60-81/82+, education, employment; missingness is a separate group. A group needs n >= 100 for gate T05/T06. Main point rule stays the median. Mean bias and MZ instead use the numeric expectation sum(k*p_k), an explicitly auxiliary equal-distance interpretation.

For MZ, regress observed numeric A170 on an intercept and expected score, report country-cluster CR1 covariance, t intervals and approximate joint F test of intercept 0 and slope 1. This is not a test of unbiasedness of a conditional median.

For direction, increase A173 by one only when observed 1-9, hold all other inputs fixed, and count an expected-score drop greater than 0.05. This checks associative model behaviour, not causality.

## Test register

| ID | Statistic | Green | Amber | Red | Action |

|---|---|---|---|---|---|

| T01 | 1 - champion MAE / baseline MAE | skill >= 0.20 | 0.05 <= skill < 0.20 | skill < 0.05 | Red: reject predictive-use sign-off; amber: limited benefit; green: baseline benefit established. |

| T02 | paired MAE gain and Holm p | gain >= 0.05 and adjusted p < 0.05 | all other cases | gain <= -0.05 and adjusted p < 0.05 | Red: recommend review against the frozen challenger; no automatic refitting or replacement. |

| T03 | paired MAE gain and Holm p | gain >= 0.05 and adjusted p < 0.05 | all other cases | gain <= -0.05 and adjusted p < 0.05 | Same as T02; small superiority alone does not establish practical advantage. |

| T04 | test MAE / selected training-CV MAE - 1 | degradation <= 0.10 | 0.10 < degradation <= 0.20 | degradation > 0.20 | Amber/red: inspect generalisation gap; do not retune against this test. |

| T05 | max eligible subgroup MAE minus overall MAE | gap <= 0.30 | 0.30 < gap <= 0.50 | gap > 0.50 | Red: withhold unrestricted use in flagged groups; exploratory group flags are not multiplicity-controlled discoveries. |

| T06 | max absolute mean(y - expected numeric score), eligible groups | bias <= 0.25 | 0.25 < bias <= 0.50 | bias > 0.50 | Review flagged groups; MZ is a corrected auxiliary diagnostic, not validation of median unbiasedness. |

| T07 | fraction with expected score decreasing by more than 0.05 | fraction <= 0.05 | 0.05 < fraction <= 0.15 | fraction > 0.15 | Amber/red: investigate response behaviour in Part III; no monotonic constraints fitted after testing. |

| T08 | held-country champion MAE / same-country champion MAE - 1 | degradation <= 0.10 | 0.10 < degradation <= 0.20 | degradation > 0.20 | No public release to unseen countries; red limits transfer and does not by itself reject same-country use. |

## Interpretation and boundaries

Retain frozen champion for research in represented contexts if T01 is not red; T02/T03 amber means no demonstrated practical superiority; T05/T06 red precludes unrestricted subgroup sign-off. Never silently replace/refit from test results. Transfer remains research-only. Any remedial model change returns to Develop and requires new independent evidence.

Practical MAE margin 0.05 is a declared research convention (five fewer absolute-error points per 100 records), not a monetised benefit or universal safety standard. Subgroup and transfer limits likewise are governance conventions fixed without final-test results.

The six held-out countries are scored through the frozen internal unknown-country encoding; the public prediction command continues to reject unsupported countries. Report all six countries and the pooled country mix; six contexts are weak evidence for broad transportability.

## Inferential and causal questions

Keep the 30-country training-only descriptive scope from Develop. Audit weighting and missing-income sensitivity without ranking inferential estimators by predictive accuracy. The three pooling schemes target different summaries. Run a training-only random-label placebo to check weighted-gap behaviour; it cannot establish exchangeability or remove hidden confounding.

Not identified: effect, SE, CI and hidden-confounding robustness value N/A. Proposed trial: randomise employment-programme offers, baseline-unemployed adults 18-64, 12-month A170 primary outcome, no peeking; ITT identifies the offer effect.

## Evaluation control and reproducibility

Seal this protocol and frozen-file checksums locally before final evaluation. No Git commit or push is made, as requested by the student. Record the protocol SHA-256, source/model/reference hashes, evaluation-code hash, versions, seeds and timestamps. Local timestamps are not independent third-party preregistration. Validate code on synthetic fixtures before evaluation. Write private respondent predictions and IDs only to ignored 03_assure/local/. Commit aggregate results only. Seal the evaluation on first access; later invocations reuse saved results. Any implementation repair must be recorded and must not alter model choices, thresholds or test cases.

Expected output: a short English PDF (approximately two pages of prose, plus tables/charts), aggregate CSV/JSON, figure(s), and executable code. Define/Develop source, model and results remain unchanged.
