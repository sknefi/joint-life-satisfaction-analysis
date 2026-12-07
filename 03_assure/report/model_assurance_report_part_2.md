# Model Assurance Report - Part II: Uncertainty

## 1. What the uncertainty means

The frozen histogram gradient boosting model predicts ten probabilities for life satisfaction (A170, 1-10). Its point forecast is the distribution median. We use saved Part I predictions: <b>10,079 people in 30 known countries</b>, plus a separate test of <b>9,296 people in six unseen countries</b>. No model was retrained or recalibrated. This is a follow-up of Part I, not a new independent test.

For each person, the 5th and 95th percentiles give a <b>nominal 90% prediction range for one new answer</b>. This is not a confidence interval for the mean. It is model-based, with no guaranteed coverage. Discrete scores can make its probability mass exceed 90%.

## 2. Do the probabilities match reality?

![Calibration of high-satisfaction probabilities](../figures/part2_probability_calibration.png)

Ten fixed probability bins compare predicted and observed high satisfaction (scores 7-10). A well-calibrated curve follows the diagonal. Only bins with at least 30 people are plotted; every nonempty bin contributes to ECE, the weighted average absolute calibration gap. Lower ECE is better; it depends on binning and sample size.

| Test group | People | Mean predicted<br/>7-10 (%) | Observed<br/>7-10 (%) | ECE<br/>(pp) | Range coverage<br/>(%, 95% interval) | Mean range<br/>span |

|---|---|---|---|---|---|---|

| Known countries | 10,079 | 72.1 | 72.1 | 1.58 | 96.5 [96.1, 96.8] | 5.31 |

| Unseen countries | 9,296 | 74.1 | 72.8 | 2.13 | 96.4 [96.0, 96.8] | 5.24 |

| Georgia* | 440 | 55.0 | 51.6 | 7.24 | 95.5 [93.4, 97.3] | 7.72 |

| Albania* | 292 | 67.6 | 67.1 | 9.09 | 96.6 [94.2, 98.6] | 6.52 |

Span = upper minus lower score, in satisfaction points; pp = percentage points. *Georgia and Albania are subsets of the known-country test, selected after their high errors in Part I. These are exploratory checks, not independent tests.

Overall high-satisfaction probabilities are reasonably close to observed frequencies. We also checked each of the ten scores separately; their mean ECE is 0.43 pp on the main test (full tables in the repository). <b>The prediction ranges are broad:</b> main-test coverage is 96.5%, above nominal 90%, with mean model mass 96.0%. Georgia needs an average span of 7.72 points. High coverage alone does not mean precise predictions.

## 3. Limits and practical use

The 95% intervals use 2,000 paired bootstrap resamples within countries, with fixed country sizes and equal respondent weights. They are approximate, pointwise and conditional on the fitted model; missing survey-design information may make them too narrow. Bootstrap resampling here measures evaluation uncertainty, not uncertainty in fitted parameters. The champion's median differs from forest by 0.28 points on average, and from ordinal regression by 0.36; model choice still matters.

Existing training-only descriptive gaps remain: high versus low income 34.24 pp [95%: 32.18, 36.13]; paid work versus unemployment 18.67 pp [16.22, 21.22]. These approximate confidence intervals describe weighted population gaps. The causal effect of getting a job and its interval remain unidentified.

<b>Keep the Part I restrictions.</b> Overall calibration does not approve every subgroup or future survey wave. Georgia and Albania have larger calibration gaps and small samples. Show probabilities and ranges alongside point scores; do not treat them as certainty about an individual.

Reproduce: make assure-uncertainty; make assure-uncertainty-report. Inputs and full instructions: README.md and 03_assure/README.md. Source: EVS/WVS, ZA7505 v5.0.0, doi:10.4232/1.14320.
