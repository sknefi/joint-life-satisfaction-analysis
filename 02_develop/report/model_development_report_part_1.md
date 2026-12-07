# Model Development Report - Part 1: Candidates and assumptions | What we will model and why

## 1. Three questions, three different goals

We use the EVS part of Joint EVS/WVS v5.0.0: <b>59,438 respondents in 36 countries, surveyed in 2017-2021</b>. One row is one person, observed once. Life satisfaction A170 has ordered answers 1-10.

| Question | Approach and reason | Main assumption |

|---|---|---|

| Prediction: what will a new respondent answer? | A median/frequency baseline and three classifiers. Compare a simple ordered model with two flexible tree methods. | The non-target answers are available; new cases resemble the training population. |

| Inference: how common is satisfaction 7-10, and how do groups differ? | Weighted proportions and income/employment gaps, with bootstrap uncertainty. | The sample and weights inform the stated population; selection and dependence are adequately handled. |

| Causality: what is the effect of obtaining paid work? | Not identifiable from this survey. Plan a longitudinal study or target trial. | Pre-job confounders, timing, comparable groups and a well-defined treatment are needed. |

## 2. Prediction: why these candidates?

Each approach returns ten probabilities. The point prediction is their <b>median</b>. Our main score is <b>MAE</b>: average absolute error in satisfaction points; lower is better. Treating score distances numerically is a working approximation.

| Model and idea | Assumption and likely failure | Repair and verdict |

|---|---|---|

| Baseline: give everyone the training distribution and its median. | Overall response frequencies transfer. Ignoring personal differences creates bias but little fitting variance. | Keep it as the minimum benchmark. <b>Assumptions plausible as a reference.</b> |

| Ordinal logistic + L2: one weighted score and ordered cutoffs. | Effects are additive and shared across cutoffs. Missing bends/interactions causes bias; too many weights adds variance. | Use age squared and penalize large weights with L2; compare flexible models. <b>Assumptions plausible, with a shared-effect risk.</b> |

| Random forest: average 200 decision trees. | Enough examples support useful splits and interactions. Deep trees or sparse groups add variance; extremes may be flattened. | Limit depth and require larger leaves. <b>Assumptions plausible with regularization.</b> |

| Histogram boosting: add small trees to improve predictions. | Shallow interactions capture signal. Too much flexibility overfits; new contexts need validation. | Tune learning rate, leaf size and L2; stop early. <b>Assumptions plausible for represented contexts.</b> |

<b>What they optimize:</b> the baseline median minimizes absolute error; probabilities are training frequencies. The ordinal model uses nine threshold-logistic losses plus an L2 penalty (not exact ordered-logit likelihood). Forest uses Gini split impurity; boosting uses multiclass log loss. The two tree classifiers do not enforce outcome order during fitting.

<b>Expected ranking:</b> boosting may capture health/control/income interactions best. Ordinal may compete when survey noise limits useful complexity. Forest provides an averaging alternative. Similar CV errors, weak calibration or poor country transfer would change this expectation.

---

## 3. Inputs and validation: keep evaluation separate

Inputs are sex, age, education, employment, household-income decile, health, trust, perceived control and country. We predict after the non-target questionnaire is answered, for research use. A170, IDs, weights, dates, year and interview mode are excluded. Happiness is a separate near-proxy sensitivity; demographic-only and demographic/economic models check simpler input sets.

Age and age squared use training-fold median imputation and standardization, with a missing-age flag. Other codes become category indicators, including missingness. <b>Age 82 means 82+</b>. Missing targets are excluded from learning; missing predictors are retained. The source CSV is unchanged.

With seed 42, reserve <b>six whole countries</b> for transfer testing. Within the other 30, split valid respondents approximately 70% training, 10% production validation and 20% final test, stratified by country and outcome. In five-fold CV, train on four parts and validate on the fifth, refitting preprocessing each time. Country-group CV separately checks transfer within the training countries.

Choose lowest CV MAE; use RPS for exact ties and prefer ordinal if within one standard error of the best model. Keep the baseline if no candidate improves it. Log loss checks probability assigned to the true answer; RPS also respects answer order. Check calibration and group errors. Open production validation only after selection; final tests belong to Assure.

## 4. Inference: estimate descriptive population quantities

<b>Revision from Define:</b> fitted inference covers the <b>30 training-country populations</b>, not all 36. We estimate satisfaction 7-10 among private-household adults in 2017-2021, plus high-income (deciles 9-10) minus low-income (1-2), and paid full/part-time work minus unemployment. These are associations.

Use weighted ratios. Within-country weights are gwght / pi, where pi is the known training retention rate in each country/outcome group. Pool using wght_eq1000 for roughly equal country size; compare pwght population-size weighting. These pooling rules answer different questions. Report counts and effective sample sizes; suppress groups below 30 raw or effective cases.

Use 1,000 respondent bootstrap draws within fixed countries. Missing survey-design and cluster identifiers may make intervals too narrow; income/target nonresponse and measurement error can bias estimates. More rows do not remove that bias. <b>Verdict for full design-based inference: violated and likely harmful.</b> Obtain design identifiers and better nonresponse information; meanwhile label intervals approximate.

## 5. Causality: the current data cannot identify the effect

The question remains: for adults 18-64 unemployed at baseline, what is the effect on A170 at 12 months of entering paid work within three months? EVS has current employment and satisfaction once, without the required baseline or transition timing.

Better prior health can raise both employment and satisfaction, creating upward confounding; the net bias is unknown. Current income may be a mediator, so adjusting for it can remove part of the total effect. We need pre-treatment confounders, overlap, consistent treatment and no material spillovers. <b>Verdict: violated and likely harmful; repair the design.</b>

Follow initially unemployed adults over time, recording baseline well-being, health, job history and job entry. Then use a target-trial design with adjustment or a doubly robust estimator, checking overlap, balance and attrition. Identification comes before estimation; cross-fitting and a suitable outcome or propensity model address estimation. Randomizing a job-programme offer identifies the offer effect, not automatically employment's effect. <b>Effect and standard error: N/A.</b>

Source: EVS/WVS, Joint EVS/WVS 2017-2022, ZA7505 v5.0.0, doi:10.4232/1.14320. Code, saved results and full instructions: <link href='https://github.com/sknefi/joint-life-satisfaction-analysis#readme' color='#168C8C'>project README</link> and 02_develop/results/.
