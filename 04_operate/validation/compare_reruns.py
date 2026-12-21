"""Compare the author's regenerated outputs with the original hand-in; aggregate evidence only."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--original', type=Path, required=True)
parser.add_argument('--rerun', type=Path, required=True)
args = parser.parse_args()
out = Path(__file__).resolve().parent
relative = Path('code/analysis/outputs')
original, rerun = args.original / relative, args.rerun / relative
names = [
    'backtest_bias_by_type', 'backtest_by_cancer_type', 'backtest_by_period',
    'backtest_calibration', 'backtest_comparisons', 'backtest_overall',
    'backtest_per_1000', 'test_register', 'uncertainty_calibration',
    'uncertainty_models', 'stress_broken_feed', 'stress_drift_psi',
    'stress_ranges', 'stress_scenario', 'stress_sensitivity',
]
rows = []
for name in names:
    filename = name + '.csv'
    left = pd.read_csv(original / 'results' / filename)
    right = pd.read_csv(rerun / 'results' / filename)
    pd.testing.assert_frame_equal(left, right, atol=1e-10, rtol=1e-10)
    rows.append(dict(file=filename, matches=True, rows=len(left)))
pd.DataFrame(rows).to_csv(out / 'reperformed_file_comparisons.csv', index=False)

filename = 'test_xgb_intervals.parquet'
left = pd.read_parquet(original / 'predictions' / filename)
right = pd.read_parquet(rerun / 'predictions' / filename)
pd.testing.assert_frame_equal(left, right, atol=1e-10, rtol=1e-10)
numeric = left.select_dtypes(include='number').columns
maximum = float(np.max(np.abs(left[numeric].to_numpy() - right[numeric].to_numpy())))
result = dict(notebooks_completed=['09', '10', '11'], tables_compared=len(rows),
              tables_match=True, individual_intervals_match=True,
              individual_interval_rows=len(left), interval_maximum_difference=maximum,
              absolute_tolerance=1e-10, relative_tolerance=1e-10,
              scope='Compare outputs after successful execution of all code cells in notebooks 09-11.')
(out / 'reperform_comparisons.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
