# Independent Validation Report
Reviewer: Filip Karika. Reviewed project: Ondřej Zetek, MSK-CHORD.

## 1. Findings

### F1. Individual uncertainty is stated too strongly
Area: Qualitative. Severity: Moderate.

**Evidence and why it matters.** Assurance p.4 promises coverage of a patient's true risk and about +/-10 percentage points near the cut-off. Its 50 refits measure training-sample variability. Although the report acknowledges era drift, it does not establish individual coverage. Agreement with 1/10 observed group risks is not that test.

**Recommendation.** Call these bootstrap variability bands; remove the individual coverage promise and retain the separate calibration assessment [1].

### F2. An extreme prediction is not a proven lower bound
Area: Qualitative. Severity: Moderate.

**Evidence and why it matters.** Assurance pp.6-7 calls extreme-case risks lower bounds. Rerunning confirms a flat response for one patient above CEA about 424 ng/ml, including at 100,000. This shows lack of extrapolation, without proving that the true risk is higher.

**Recommendation.** Flag unsupported extrapolation for review. Remove the lower-bound claim unless additional assumptions and evidence justify it.

### F3. The clinical trial is not a matched causal benchmark
Area: Qualitative. Severity: Moderate.

**Evidence and why it matters.** Assurance p.3 uses disagreement with KEYNOTE-189 to prove hidden confounding. That trial studied pembrolizumab plus chemotherapy in nonsquamous lung cancer [2]. Here, 169/470 immunotherapy patients had no chemotherapy in the initial regimen, and 72/656 eligible patients had squamous cancer.

**Recommendation.** Use the trial as context. Align populations and regimens before comparison; disagreement alone does not identify confounding.

### F4. Four treatment assignments use future information
Area: Qualitative. Severity: Low.

**Evidence and why it matters.** Development p.3 claims no immortal time. In cohorts.py:109-130, four of 470 immunotherapy patients start it 1-9 days after follow-up begins. They must survive to receive it [3]. Excluding them changes HR only from 0.985 to 0.982; this diagnostic is not a causal correction.

**Recommendation.** Align assignment with time zero or use a valid grace-period design. Qualify the claim; day-42 analysis concerns survivors only.

## 2. Validation coverage

| Area | Depth | Evidence and limits |
|---|---|---|
| Purpose, concept and documentation | Qualitative | Predicts death within 12 months at the six-month visit, for five MSK cancer types. Reports, data and instructions are supplied. Research use is supported; clinical and causal claims remain restricted. |
| Replication | Own recalculation + re-performed | 542 independent comparisons. Notebooks 09-11 rerun with locked libraries; all 15 result tables and 6,003 risk-band rows match. Full tuning searches were not rerun. |
| Data quality and target | Own recalculation + source review | Raw outcomes, first samples, cancer types and eras agree: 24,950 raw patients, 24,948 descriptive and 21,598 landmark. Missingness, ranges and uniqueness checked; 36% of test outcomes censored before 12 months. |
| Leakage | Source review + re-performed tests | No training/test patient overlap; preprocessing stays within folds. The day-182 cutoff test passes on 1,000 patients. Static NLP-field timing cannot be independently established. F4 concerns causal assignment. |
| Representativeness | Own recalculation + re-performed | One specialist centre; panel versions proxy time. PSI: 3 inputs above 0.25, 1 between 0.1 and 0.25, 91 below 0.1. No other-hospital evaluation is available. |
| Method and training | Qualitative + own recalculation | Reviewed objectives, folds, tuning and early stopping. Held-out fold scores match for all 14 combinations. Champion train/CV/test Brier: 0.0787/0.0991/0.0889. Cox assumptions remain approximate; weighting cannot remove unmeasured confounding. |
| Performance and uncertainty | Own recalculation + re-performed | Metrics, paired comparisons and survival intervals reproduce; all 50 refits rerun. KM/IPCW rely on independent censoring. Breast-cancer risk is overestimated by 3.3 points. See F1 for individual bands. |
| Behaviour | Re-performed + use cases | Reran sensitivity, extremes and missing-NLP scenarios. Pessimistic inputs raise mean risk from 18.6% to 36.4%. Missing NLP worsens Brier from 0.0889 to 0.1024 and lowers flags. See F2. |
| Stability, fairness and complexity | Re-performed + exploratory recalculation | Five seeds: Brier 0.0883-0.0898. Champion wins all five cancers. Sex/race calibration checked exploratorily; groups below 50 suppressed. No fairness certification. Complex models outperform the baseline; utility assumes 3:1 costs. |
| Implementation and use | Re-performed + use cases | All 44 tests pass (6 real-data). New public-API fit matches 6,003 risks exactly. CLI and save/load work; invalid inputs are refused. Human review and missing-feed monitoring remain necessary. |

## 3. Numerical results

| Candidate | Test Brier | Test AUC |
|---|---:|---:|
| XGBoost, landmark | 0.0889 | 0.898 |
| Elastic-net Cox | 0.0931 | 0.890 |
| Neural network | 0.0930 | 0.888 |
| XGBoost, day 0 | 0.1141 | 0.832 |
| Kaplan-Meier baseline | 0.1391 | 0.659 |

All 542 independent checks are within the recorded tolerances. All 44 package tests pass. Public API predictions match all 6,003 test risks exactly. Rerun notebooks 09-11 and their individual interval file match the hand-in.

Decision: keep XGBoost as a bounded research reference; request F1-F4 changes before stronger individual, clinical or causal claims.

Full hyperparameter searches and new external-hospital validation were not performed. All eight causal point estimates were recalculated; bootstrap CIs were rerun for the primary analysis only. See README and the evidence files for reproduction.

Sources: supplied Definition, Development and Assurance reports; submitted code/data. Van Calster et al. (2019), doi:10.1186/s12916-019-1466-7. Gandhi et al. (2018), doi:10.1056/NEJMoa1801005. Hernán et al. (2016), doi:10.1016/j.jclinepi.2016.04.014.
