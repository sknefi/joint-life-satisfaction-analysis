"""Collect the four independently recalculated check tables; fail on a discrepancy."""
import json
from pathlib import Path

import pandas as pd

root = Path(__file__).resolve().parent
files = {'prediction_cv_calibration_uncertainty': 'prediction_checks.csv',
         'survival': 'survival_checks.csv', 'treatment_comparison': 'causal_checks.csv',
         'raw_data_and_segments': 'raw_and_segments_checks.csv'}
tables = {name: pd.read_csv(root / filename) for name,filename in files.items()}
combined = pd.concat(tables.values(), ignore_index=True)
combined.to_csv(root / 'number_checks.csv', index=False)
hr = tables['treatment_comparison']
hr = hr[hr.check.str.endswith(': hr')]
result = dict(comparisons=len(combined), within_tolerance=int(combined.passed.sum()),
              outside_tolerance=int((~combined.passed).sum()),
              groups={name:len(table) for name,table in tables.items()},
              largest_hr_difference=float(hr.absolute_difference.max()),
              cox_solver_comparisons=hr.drop(columns=['passed','tolerance']).to_dict('records'),
              scope='Independent recalculation from supplied raw outcomes, processed cohorts, saved predictions and intervals. Fresh execution is recorded separately in reperform_comparisons.json and integration_checks.json.')
(root / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
print(f"{result['comparisons']} comparisons; {result['outside_tolerance']} outside tolerance.")
if result['outside_tolerance']:
    raise SystemExit(1)
