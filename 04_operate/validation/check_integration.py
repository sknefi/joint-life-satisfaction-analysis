"""Independent end-to-end checks of the public interface; run in a working copy."""
import argparse
import json
from pathlib import Path
import subprocess
import warnings

import numpy as np
import pandas as pd

from chordsurv.api import InputError, InputWarning, RiskPredictor
from chordsurv.data import load_groups, load_landmark

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--project', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
root, out = args.project.resolve(), args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
code = root / 'code'
data = load_landmark()
train, test = data[~data.test_era], data[data.test_era]
model = RiskPredictor('xgb', 'landmark').fit(train, load_groups())
with warnings.catch_warnings():
    warnings.simplefilter('ignore', InputWarning)
    risk = model.predict(test).risk_12m
reference = pd.read_parquet(code / 'analysis/outputs/predictions/test_xgb_landmark.parquet').risk.reindex(test.index)
maximum = float(np.max(np.abs(risk - reference)))
assert np.allclose(risk, reference, atol=1e-12, rtol=0), maximum
cases = test.iloc[:20].copy()
path = out / 'temporary_model.pkl'
model.save(path)
with warnings.catch_warnings():
    warnings.simplefilter('ignore', InputWarning)
    restored = RiskPredictor.load(path)
    assert np.array_equal(model.predict(cases).risk_12m, restored.predict(cases).risk_12m)
bad_checks = []
for name, changed in [('invalid_ecog', cases.assign(lm_ecog=7)),
                       ('unsupported_cancer', cases.assign(cancer_type='Melanoma')),
                       ('missing_column', cases.drop(columns='lm_ecog'))]:
    try:
        model.predict(changed)
    except InputError:
        bad_checks.append(name)
    else:
        raise AssertionError(name)
mixed = cases.copy()
mixed.iloc[0, mixed.columns.get_loc('lm_ecog')] = 7
with warnings.catch_warnings():
    warnings.simplefilter('ignore', InputWarning)
    dropped = model.predict(mixed, on_error='drop').risk_12m
    clean = model.predict(cases).risk_12m
assert np.isnan(dropped.iloc[0]) and np.array_equal(dropped.iloc[1:].to_numpy(), clean.iloc[1:].to_numpy())

# Exercise the installed CLI, using only a temporary list of patient IDs.
ids = out / 'temporary_ids.txt'
ids.write_text('\n'.join(cases.index) + '\n')
cli = code / '.venv/bin/chordsurv'
cli_output = out / 'temporary_cli_risks.csv'
p = subprocess.run([str(cli), 'predict', '--model', str(path), '--patients', str(ids), '--out', str(cli_output)],
                   cwd=code, capture_output=True, text=True, check=True)
cli_risk = pd.read_csv(cli_output, index_col=0).risk_12m.reindex(cases.index)
assert np.allclose(cli_risk, clean, atol=1e-12, rtol=0)
demo = subprocess.run([str(cli), 'demo'], cwd=code, capture_output=True, text=True, check=True)

# The copy's existing feature-cutoff test is part of the unmodified 44-test suite.
result = {'test_patients':len(test), 'package_vs_analysis_max_probability_difference':maximum,
          'save_load_identical':True, 'cli_predict_matches':True, 'cli_demo_passed':True,
          'invalid_inputs_rejected':bad_checks, 'row_drop_preserves_other_risks':True}
(out / 'integration_checks.json').write_text(json.dumps(result, indent=2) + '\n')
(out / 'cli_demo.log').write_text(demo.stdout + demo.stderr)
(out / 'cli_predict.log').write_text(p.stdout + p.stderr)
# Do not include patient identifiers, individual risks or a new model in validation deliverables.
for temporary in [path, ids, cli_output]:
    temporary.unlink()
print(json.dumps(result, indent=2), flush=True)
