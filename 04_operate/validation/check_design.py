"""Additional cohort-timing and demographic-calibration checks; aggregates only."""
import json

import numpy as np
import pandas as pd

from verify_numbers import DATA, OUT, PRED, km, metrics
from verify_causal import estimate

cohort = pd.read_parquet(DATA / 'causal.parquet')
cohort = cohort[cohort.eligible]
delayed = cohort.treated.eq(1) & cohort.days_to_immuno.gt(0)
result = {
    'eligible_n':len(cohort), 'immunotherapy_n':int(cohort.treated.sum()),
    'immunotherapy_with_chemotherapy_n':int(cohort.loc[cohort.treated.eq(1), 'immuno_with_chemo'].sum()),
    'immunotherapy_without_chemotherapy_n':int((cohort.treated.eq(1) & ~cohort.immuno_with_chemo).sum()),
    'squamous_n':int(cohort.cancer_type_detailed.eq('Lung Squamous Cell Carcinoma').sum()),
    'immunotherapy_after_time_zero_n':int(delayed.sum()),
    'delay_min_days':float(cohort.loc[delayed, 'days_to_immuno'].min()),
    'delay_max_days':float(cohort.loc[delayed, 'days_to_immuno'].max()),
    'original_primary_point_estimate':estimate(cohort),
    'excluding_delayed_starts_point_estimate':estimate(cohort[~delayed]),
    'interpretation':'Excluding delayed starts is an exploratory diagnostic, not a causal correction.'}
(OUT / 'design_checks.json').write_text(json.dumps(result, indent=2) + '\n')

landmark = pd.read_parquet(DATA / 'landmark.parquet', columns=['test_era','time','event','sex','race','cancer_type'])
test = landmark[landmark.test_era]
risk = pd.read_parquet(PRED / 'test_xgb_landmark.parquet').risk.reindex(test.index)
rows = []
for field in ['sex', 'race']:
    for label, data in test.groupby(test[field].fillna('Unknown')):
        n = len(data)
        row = dict(field=field, group=label, n=n, reported=n >= 50)
        if n >= 50:
            t, e = data.time.to_numpy(), data.event.to_numpy()
            predicted = risk.reindex(data.index).to_numpy()
            observed = 1 - km(t, e, 12)['S']
            row.update(mean_risk=float(predicted.mean()), observed_risk=observed,
                       bias_pp=float(100 * (predicted.mean() - observed)), brier=metrics(t,e,predicted)['brier'])
        rows.append(row)
pd.DataFrame(rows).to_csv(OUT / 'demographic_calibration.csv', index=False)
print('Saved cohort-timing and exploratory demographic calibration evidence.', flush=True)
print(json.dumps(result, indent=2), flush=True)
