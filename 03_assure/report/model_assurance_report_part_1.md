# Model Assurance Report - Part I: Backtesting



## 1. What was tested

Four models from Develop were tested without retraining: histogram gradient boosting (champion), random forest, ordinal logistic regression and a baseline using the training median. They predict life satisfaction A170 (1-10) for EVS-style respondents. The plan and test limits were fixed before evaluation. The original split was kept: <b>10,079 new respondents in 30 known countries</b>, plus <b>9,296 respondents in six unseen countries</b>.

MAE is the average absolute error of the median prediction, in satisfaction points; lower is better. All models were tested on the same people, with equal weight. We used 2,000 paired bootstrap samples within countries (1,000 for group intervals). The 95% intervals are approximate: missing survey-design information may make them too narrow. Holm correction covers both model comparisons and the mean-calibration check. Group bias is the average true score minus the expected score.


## 2. Main results

| Model | Train MAE | CV MAE | Test MAE [95% interval] | Log loss | RPS |

|---|---|---|---|---|---|

| Baseline | 1.566 | 1.565 | 1.588 [1.559, 1.618] | 2.010 | 0.1268 |

| Ordinal | 1.252 | 1.255 | 1.263 [1.240, 1.287] | 1.806 | 0.1008 |

| Random forest | 1.147 | 1.250 | 1.252 [1.228, 1.276] | 1.751 | 0.0991 |

| Boosting | 1.175 | 1.225 | 1.229 [1.206, 1.255] | 1.720 | 0.0970 |

Boosting reduces MAE by <b>22.58%</b> compared with the baseline. Its test error is close to cross-validation; earlier production-validation MAE was 1.213. Log loss and RPS also favour boosting on this main test. Training used 34,740 people; earlier validation used 5,007.

Its MAE gain is 0.0227 over the forest [95%: 0.0118, 0.0334; adjusted p=0.0020] and 0.0334 over ordinal regression [0.0214, 0.0464; p=0.0015]. Both differences are statistically clear but below our <b>0.05-point practical margin</b>. The intervals themselves are not adjusted for multiple comparisons.


## 3. Test plan and decisions

| Check | Limits fixed before testing | Result | Action |

|---|---|---|---|

| T01 Improvement over baseline | Pass >=20%; review 5 to <20%; fail <5% | <font color='#1D7544'><b>PASS</b></font><br/>22.58% | Useful baseline improvement. |

| T02 Gain over forest | Pass >=+0.05; fail <=-0.05; both need p<0.05. Otherwise review. | <font color='#A66600'><b>REVIEW</b></font><br/>0.0227 | Gain is small; keep alternatives. |

| T03 Gain over ordinal | Same rule as T02. | <font color='#A66600'><b>REVIEW</b></font><br/>0.0334 | Gain is small; keep alternatives. |

| T04 CV-to-test error increase | Pass <=10%; review >10 to 20%; fail >20% | <font color='#1D7544'><b>PASS</b></font><br/>0.38% | No large overall deterioration. |

| T05 Largest group error gap | Pass <=0.30; review >0.30 to 0.50; fail >0.50 | <font color='#B5373A'><b>FAIL</b></font><br/>+0.930 | Restrict use in weak groups. |

| T06 Largest absolute group bias | Pass <=0.25; review >0.25 to 0.50; fail >0.50 | <font color='#1D7544'><b>PASS</b></font><br/>0.180 | Small bias; calibration still needs work. |

| T07 Wrong-way response | Pass <=5%; review >5 to 15%; fail >15% | <font color='#1D7544'><b>PASS</b></font><br/>4.84% | Close to the limit; check in Part III. |

| T08 New-country error increase | Same percentage limits as T04. | <font color='#1D7544'><b>PASS</b></font><br/>-3.25% | Keep the current country limits. |

The limits are project choices. A 0.05 MAE gain means five fewer absolute-error points per 100 people. Group checks require at least 100 cases. Exact rules and supporting results are in the repository.


---



## 4. Where the model struggles

![Prediction errors by country and reported satisfaction](../figures/part1_error_distribution.png)

Left: country errors with pointwise 95% intervals; red and amber follow the group-error limits. Right: errors for each reported satisfaction score. The dashed line is the overall MAE.

<b>Georgia (GE) and Albania (AL) are the weakest countries:</b> MAE 2.159 (440 people) and 1.856 (292 people). Low satisfaction is also difficult: for people who answered 1, MAE is 4.760 (204 people). These groups explain why a good overall average is not enough.


## 5. Further checks

<b>Calibration:</b> the Mincer-Zarnowitz check gives intercept -0.563, slope 1.076 and adjusted p=0.0021, using 30-country robust errors. Mean predictions are not perfectly calibrated. This uses expected numeric scores; the main MAE still uses the distribution median. The numeric-scale assumption is an extra simplification.

<b>Direction:</b> increasing perceived control by one point lowered the expected prediction by more than 0.05 in 4.84% of 8,354 profiles [95%: 4.42-5.28%]. This passes narrowly; the interval crosses the 5% limit. It checks model behaviour, not a causal effect.

<b>Unseen countries:</b> boosting MAE is 1.190 [1.165, 1.215]. The forest is slightly better on MAE (1.184), while boosting has better probability scores. The different country mix can explain the lower error. These six countries do not prove generalisation to other countries or later years. The public predictor still rejects unsupported countries.


## 6. Population estimates and causality

Existing training-only weighted estimates remain: high satisfaction (scores 7-10) 71.18% [95%: 70.60-71.77%]; high- versus low-income gap 34.24 percentage points [32.18-36.13]; paid-work versus unemployment gap 18.67 [16.22-21.22]. These approximate intervals do not remove missing-data or measurement bias. Different pooling weights answer different population questions, so MAE cannot rank them.

A training-only random-label check produced a near-zero weighted gap (-0.005 percentage points). It checks the calculation, not hidden confounding.

The causal effect of getting a job, its interval and a hidden-confounding robustness value remain unavailable. A future study could randomise job-programme offers, follow initially unemployed adults aged 18-64 for 12 months and pre-specify A170 as the primary outcome, without peeking. This would identify the effect of the offer; the employment effect needs further assumptions.


## 7. Conclusion

<b>Keep boosting as a research reference with limits.</b> It clearly beats the baseline, but its advantage over simpler models is small. Do not approve unrestricted use, especially in Georgia and Albania. Any model change needs fresh independent validation. Probability uncertainty and stress checks follow in Parts II and III.

Code, complete test rules and reproduction steps: README.md and 03_assure/README.md. Source: EVS/WVS (2024), ZA7505 v5.0.0, doi:10.4232/1.14320.
