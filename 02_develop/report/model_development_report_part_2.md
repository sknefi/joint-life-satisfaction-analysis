# Model Development Report - Part 2: Training and tuning | What we fitted and what we learned

## 1. Training summary: only training data guided the choice

The original split is unchanged: <b>34,740 training</b>, 5,007 production-validation, 10,079 same-country final-test and 9,296 six-country final-test respondents. Another 316 lack a valid target. All tuning and inferential fitting use training data only; no final-test scores appear here.

| Approach / learned fit | Training criterion | Chosen settings | Optimizer / check | CV MAE<br/>+/- SE* |

|---|---|---|---|---|

| <b>Baseline</b><br/>Median 8; ten class frequencies | Absolute-error median / empirical frequencies | None | Closed form; no iterative solver | 1.565<br/>+/- 0.009 |

| <b>Ordinal logistic</b><br/>81 coefficients and 9 ordered cutoffs | Threshold logistic loss + L2 | alpha 0.01 | L-BFGS-B; 135 iterations; convergence check passed | 1.255<br/>+/- 0.007 |

| <b>Random forest</b><br/>200 trees | Gini split impurity | Depth 14; leaf >= 10; features 0.7 | Greedy tree splits; bootstrap averaging; seed 42 | 1.250<br/>+/- 0.005 |

| <b>Boosting</b><br/>78 rounds / 780 trees | Multiclass log loss | Rate 0.1; leaves 15; leaf >= 50; L2 1.0 | Histogram trees; early stopping; seed 42 | 1.225<br/>+/- 0.006 |

| <b>Inference</b><br/>Weighted proportion | Weighted ratio | No tuning; pre-set groups | Closed form; 1,000 bootstrap draws, seed 42 | p=0.712<br/>SE=0.0030 |

| <b>Causality</b><br/>Effect and SE: N/A | Not identified | New data/design needed | Not fitted | N/A |

<b>Boosting was selected:</b> its CV MAE is lowest, and ordinal is outside the one-SE preference band. Point scores are distribution medians; MAE measures error in satisfaction points. *SE is fold SD / sqrt(5), a descriptive tuning summary, not an independent-fold confidence interval. The inference cell instead shows its estimate and bootstrap SE.

Ordinal weight examples: very poor health -1.530, control 10/10 +1.457. These shift a latent score, not A170 directly; they are not causal effects. Full coefficients/cutoffs are saved in ordinal_parameters.json.

## 2. Criteria: what changes when the loss changes?

Log loss trains probabilities; MAE selects useful point predictions. All predictive fits are unweighted, without class balancing. For an additional loss check, fit the <b>same numeric linear model</b> with squared loss and Huber loss, keeping the five folds and clipping to 1-10 fixed.

| Alternative fitting loss | CV MAE | CV MSE |

|---|---|---|

| Squared loss: targets a conditional mean | 1.2837 | 2.9393 |

| Huber, delta=1: limits the influence of large residuals | 1.2731 | 2.9776 |

Huber slightly lowers MAE but raises MSE. Mean absolute prediction change is 0.149 points (95th percentile 0.429). This later, training-only audit uses numeric score distances. It changes no primary candidate, winner or validation rule.

An extra forest check changes Gini to entropy with other settings fixed: CV MAE 1.2504 to 1.2535. These are local split criteria, not global forest likelihoods. No test or production-validation data select either alternative.

---

## 3. Tuning: compare on the same training folds

Five-fold within-country CV refits encoding, imputation and scaling in every fold. Initial grids: ordinal alpha {0.1,1,10,100}; forest depth {6,10}, minimum leaf {20,50}, features {sqrt,0.7}, with 200 trees. Boosting tests eight seeded combinations of rate {0.05,0.1}, leaves {7,15}, minimum leaf {50,100} and L2 {0,1}.

One boundary extension checks ordinal 0.01, forest depth 14/leaf 10 and boosting leaves 23/leaf 25. This is a bounded search, not proof of a global optimum. The curve shows the ordinal penalty: stronger shrinkage is to the right; lower MAE is better.

![Training-only ordinal CV; bars show fold SE](../figures/cv_curve_readable.png)

Bars show fold SE, not individual prediction uncertainty. Country-group CV is a secondary check: Baseline 1.565; Ordinal logistic 1.282; Random forest 1.281; Boosting 1.266 MAE. It is not nested CV or a test of the six held-out countries.

Input sensitivity, without retuning: CV MAE 1.102 with happiness, 1.447 with demographic/economic inputs, 1.470 with demographics only. Happiness closely overlaps the target; these checks do not replace the primary model.

## 4. Optimizer: check how fitting stopped

<b>Ordinal:</b> L-BFGS-B, analytic gradient, ordered cutoff constraints; start with zero slopes and empirical cumulative-logit cutoffs. Initial cap 2,000, ftol=1e-9, gtol=1e-5; stricter retry if needed. Converged in 135 iterations; objective 100772.10, projected gradient per row 2.8e-05. <b>Boosting:</b> at most 200 rounds, 15% internal fold validation, patience 15, tol=1e-7; final 78 rounds, validation loss 1.9991 to 1.7282.

<b>OLS/Huber:</b> rank 73; OLS is closed form, Huber starts at OLS and uses L-BFGS-B, delta=1, maxiter=3000, ftol=1e-12, gtol=1e-7. Huber converged in 310 iterations, objective 0.8636, max gradient 2.5e-07. Convex fits need no random starts. Trees use greedy splits, not a global-optimum solver. Seeds 42/2026/2027: forest CV MAE 1.2490-1.2514; best training log loss 1.5243, spread 0.0009; boosting CV MAE 1.2244-1.2286; best training log loss 1.6144, spread 0.0053. No reselection.

## 5. Inference: proportions and gaps, not causal effects

| Training-country summary | Estimate | SE | Approx. 95% interval |

|---|---|---|---|

| Unweighted proportion | 72.57% | 0.22 pp | 72.16-73.01% |

| Equal-country-size weighted proportion | 71.18% | 0.30 pp | 70.60-71.77% |

| Population-size weighted proportion | 67.14% | 0.64 pp | 65.94-68.42% |

| Income deciles 9-10 minus 1-2 | +34.24 pp | 0.99 pp | 32.18-36.13 pp |

| Paid work minus unemployment | +18.67 pp | 1.25 pp | 16.22-21.22 pp |

All ratios use training cases in 30 countries. Within-country weights are gwght/pi, correcting the known country/outcome split retention; pooling adds wght_eq1000 or pwght. SEs and intervals use 1,000 respondent bootstraps within fixed countries. Missing survey design, nonresponse and measurement bias remain; intervals are approximate. Groups below 30 raw/effective cases are suppressed.

Income is missing for 14.70% of the original EVS subset. In the training-country sensitivity, high satisfaction is 70.85% with observed income versus 72.89% with missing income; this diagnoses selection, not an MNAR correction. <b>Causal effect and SE remain N/A:</b> EVS lacks the baseline transition and 12-month outcome.

Software: Python 3.12.14; scikit-learn 1.9.1 RandomForestClassifier / HistGradientBoostingClassifier; NumPy 2.5.4; SciPy 1.18.1 minimize / lstsq. Full settings, coefficients and diagnostics: 02_develop/results/. Seed 42. Source: doi:10.4232/1.14320.
