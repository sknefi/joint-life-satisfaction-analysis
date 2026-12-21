"""Check supplied raw outcomes/cohort membership, segmented results and weighted decisions."""
import numpy as np
import pandas as pd

from verify_numbers import CHECKS, DATA, OUT, PRED, RESULTS, ROOT, check, ipcw, km, metrics

raw = ROOT / 'data/msk_chord_2024'
patients = pd.read_csv(raw / 'data_clinical_patient.txt', sep='\t', comment='#').set_index('PATIENT_ID')
samples = pd.read_csv(raw / 'data_clinical_sample.txt', sep='\t', comment='#', low_memory=False)
specimens = pd.read_csv(raw / 'data_timeline_specimen.txt', sep='\t', comment='#')
panels = pd.read_csv(raw / 'data_gene_panel_matrix.txt', sep='\t', comment='#').set_index('SAMPLE_ID')
prepared = pd.read_parquet(DATA / 'patients.parquet')
assert patients.index.is_unique and set(patients.index) == set(prepared.index)
outcomes = patients.reindex(prepared.index)
check('raw vs processed OS_MONTHS max error', np.max(np.abs(outcomes.OS_MONTHS - prepared.os_months)), 0, 0)
check('raw vs processed death indicator disagreements', (outcomes.OS_STATUS.str.startswith('1').astype(int) != prepared.event).sum(), 0, 0)
seq_day = specimens.set_index('SAMPLE_ID').START_DATE
first = samples.assign(seq_day=samples.SAMPLE_ID.map(seq_day)).sort_values(['PATIENT_ID', 'seq_day', 'SAMPLE_ID']).drop_duplicates('PATIENT_ID').set_index('PATIENT_ID')
check('first sample selection disagreements', (first.SAMPLE_ID.reindex(prepared.index) != prepared.sample_id).sum(), 0, 0)
era = first.SAMPLE_ID.map(panels.mutations).reindex(prepared.index)
check('raw vs processed cancer-type disagreements', (first.CANCER_TYPE.reindex(prepared.index) != prepared.cancer_type).sum(), 0, 0)
check('raw vs processed sequencing-era disagreements', (era != prepared.era).sum(), 0, 0)
included = era.isin(['IMPACT341', 'IMPACT410', 'IMPACT468', 'IMPACT505'])
check('raw analysis inclusion disagreements', (included != prepared.in_study).sum(), 0, 0)
expected_landmark = prepared.index[included & (outcomes.OS_MONTHS > 6)]
lm = pd.read_parquet(DATA / 'landmark.parquet', columns=['time', 'event', 'test_era', 'era', 'cancer_type'])
check('raw-to-landmark patient membership differences', len(set(expected_landmark) ^ set(lm.index)), 0, 0)
check('raw-to-landmark remaining time max error', np.max(np.abs(patients.OS_MONTHS.reindex(lm.index) - 6 - lm.time)), 0, 0)
test = lm[lm.test_era]
t, e = test.time.to_numpy(float), test.event.to_numpy(int)
names = {'XGBoost (champion)': 'xgb_landmark', 'Elastic-net Cox': 'cox_landmark',
         'Neural network': 'nn_landmark', 'XGBoost, day 0': 'xgb_day0', 'Kaplan-Meier by type': 'km'}
predictions = {name: pd.read_parquet(PRED / f'test_{suffix}.parquet').risk.reindex(test.index).to_numpy() for name, suffix in names.items()}
weights, y = ipcw(t, e, event_side='left')
reference = pd.read_csv(RESULTS / 'backtest_per_1000.csv', index_col=0)
for name, risk in predictions.items():
    flags = risk >= .25
    counts = {'deaths flagged in time': 1000 * np.mean(weights * y * flags),
              'deaths missed': 1000 * np.mean(weights * y * ~flags),
              'unnecessary flags': 1000 * np.mean(weights * (1 - y) * flags)}
    for metric, actual in counts.items():
        check(name + ' per 1000: ' + metric, actual, reference.loc[name, metric])
rng = np.random.default_rng(42)
rng.integers(0, len(t), size=(1000, len(t)))  # Original paired-bootstrap draws precede segment draws.
number = test.index.str.extract(r'P-(\d+)', expand=False).astype(int).to_numpy()
periods = pd.qcut(number, 3, labels=['early', 'middle', 'late']).astype(str)
for filename, labels in [('backtest_by_cancer_type.csv', test.cancer_type.to_numpy()), ('backtest_by_period.csv', periods)]:
    ref = pd.read_csv(RESULTS / filename).set_index(['segment', 'candidate'])
    for segment in pd.unique(labels):
        mask = labels == segment
        w, died = ipcw(t[mask], e[mask], event_side='left')
        for name, risk in predictions.items():
            loss = w * (died - risk[mask]) ** 2
            boot = loss[rng.integers(0, mask.sum(), size=(200, mask.sum()))].mean(axis=1)
            values = {'n': mask.sum(), 'Brier': loss.mean(), 'lo': np.quantile(boot, .025), 'hi': np.quantile(boot, .975),
                      'AUC': metrics(t[mask], e[mask], risk[mask])['auc']}
            for metric, actual in values.items():
                check(filename + f' {segment}/{name}: {metric}', actual, ref.loc[(segment, name), metric])
print('Raw outcome/cohort alignment, per-1000 decisions and segmented results recalculated.', flush=True)
table = pd.DataFrame(CHECKS)
table.to_csv(OUT / 'raw_and_segments_checks.csv', index=False)
failed = table[~table.passed]
print(f'Raw and segments: {len(table)} comparisons; {len(failed)} outside tolerance.', flush=True)
if len(failed):
    print(failed.to_string(index=False), flush=True)
    raise SystemExit(1)
