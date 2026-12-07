# Model Assurance Report - Part III: Stress

## 1. Where the training data end

We kept the Part I histogram gradient boosting champion unchanged. Support was measured on its <b>34,740 original training respondents in 30 countries</b>, without test outcomes. Observed age was 18-82; <b>82 means 82+</b>, not exact age. Other inputs are survey categories: sex 1-2, education 1-3, employment 1-8, household-income decile 1-10, health 1-5, trust 1-2 and control 1-10. Missing codes are excluded from these ranges.

Seen countries: AL, AM, AZ, BA, BG, BY, CH, CZ, DE, DK, EE, ES, FI, GE, HR, HU, IS, IT, LV, ME, NL, NO, PL, PT, RO, RU, SE, SI, SK, UA. Complete ranges, categories and missing counts are in training_support.csv.

## 2. Economic stress and a case outside support

Our invented reference is a <b>45-year-old woman in Czechia</b>: middle education, full-time paid work, income decile 6, good health, cautious trust and control 7/10. The stress case changes only employment to unemployed and income to decile 2. This is a partial economic scenario, not a forecast of a recession or a causal job-loss effect.

| Synthetic case | Point score | P(score 7-10) | 90% range | Training cell n | Public API |

|---|---|---|---|---|---|

| Reference, CZ | 8 | 79.2% | [5, 9] | 50 | Accepted |

| Economic stress, CZ | 7 | 69.4% | [4, 10] | 3 | Accepted |

| Same reference in AT* | 7 | 78.0% | [5, 10] | 0 | Rejected |

| Reference, income missing | 7 | 82.3% | [5, 9] | 122 | Accepted |

Point = distribution median. Ranges cover one possible answer, not the mean; they are model-based with no coverage guarantee. Cell n counts training people with the same country, employment and income only, not the whole profile. Invented cases have no known outcomes, so accuracy and coverage cannot be tested here.

![Frozen-model probabilities for reference and economic stress](../figures/part3_economic_stress.png)

Stress moves the point score from 8 to 7 and P(7-10) by -9.82 percentage points. The direction is plausible, but only <b>3 Czech training cases</b> occupy that employment-income cell; this is weak local overlap.

*Austria (AT) was absent from training. The displayed value is an <b>internal diagnostic only</b>: the public predictor refuses it. Identical profiles in unseen Austria and France receive identical encodings and probabilities because both country indicators become all zero. This is not a learned, locally validated Austrian forecast.

## 3. Known limits and what to do

<b>Country, overlap and time:</b> the Austrian case has no training country support, and the stress cell is sparse. Refuse unsupported countries; require review for sparse contexts. EVS 2017-2021 does not validate current conditions or a future recession.

<b>Uncertain associations:</b> the stress range is [4, 10]. Part I also found a wrong-way control response in 4.84% of 8,354 profiles. Keep research-only use, show probabilities/ranges and avoid policy or individual certainty claims. Descriptive group gaps apply to observed historical groups; the causal employment effect is unidentified.

<b>Missing or wrong data:</b> missing income is accepted through the fitted missing category; it does not automatically produce a warning. All 6 invalid-input checks were rejected: absent column, invalid income code, income in currency units, age in months, unsupported country and nonnumeric income. Repair invalid inputs and flag accepted missingness for review; that review rule is a recommendation, not a new production feature.

Reproduce: make assure-stress; make assure-stress-report. Full inputs, checks and instructions: README.md and 03_assure/README.md. Source: EVS/WVS, ZA7505 v5.0.0, doi:10.4232/1.14320.
