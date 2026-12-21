"""Independent numerical review of the submitted MSK-CHORD results.

Uses NumPy/Pandas/SciPy/sklearn only. No submitted modelling helpers are imported.
Reads the peer hand-in; writes aggregate evidence beside this script.
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.model_selection import StratifiedKFold

ROOT = Path(os.environ['CHORD_REVIEW_ROOT']).resolve()
OUT = Path(__file__).resolve().parent
RESULTS = ROOT / 'code/analysis/outputs/results'
DATA = ROOT / 'code/analysis/outputs/processed'
PRED = ROOT / 'code/analysis/outputs/predictions'
CHECKS = []


def check(label, actual, expected, tolerance=1e-9):
    actual, expected = float(actual), float(expected)
    CHECKS.append(dict(check=label, actual=actual, expected=expected,
                       absolute_difference=abs(actual - expected),
                       tolerance=tolerance, passed=bool(abs(actual - expected) <= tolerance)))


def km(time, event, horizon, weights=None, z=1.959964):
    """Product-limit survival and Greenwood log-log interval, including tied events."""
    t, e = np.asarray(time, float), np.asarray(event, int)
    w = np.ones(len(t)) if weights is None else np.asarray(weights, float)
    times, inverse = np.unique(t, return_inverse=True)
    total = np.bincount(inverse, weights=w)
    deaths = np.bincount(inverse, weights=w * e, minlength=len(times))
    riskset = np.cumsum(total[::-1])[::-1]
    mask = times <= horizon
    n, d = riskset[mask], deaths[mask]
    survival = float(np.prod(1 - d / n))
    greenwood = float(np.sum(np.divide(d, n * (n - d), out=np.zeros_like(d), where=n > d)))
    se = survival * np.sqrt(greenwood)
    if 0 < survival < 1:
        delta = z * np.sqrt(greenwood) / abs(np.log(survival))
        lo, hi = survival ** np.exp(delta), survival ** np.exp(-delta)
    else:
        lo = hi = survival
    crossing = np.flatnonzero(np.cumprod(1 - deaths / riskset) <= .5)
    median = float(times[crossing[0]]) if len(crossing) else np.nan
    return dict(S=survival, se=se, lo=lo, hi=hi, median_months=median)


def censoring(time, event):
    """Reverse Kaplan-Meier. On ties, deaths leave the risk set before censoring."""
    t, e = np.asarray(time, float), np.asarray(event, int)
    times, inverse = np.unique(t, return_inverse=True)
    count = np.bincount(inverse)
    deaths = np.bincount(inverse, weights=e, minlength=len(times))
    censored = count - deaths
    exposed = np.cumsum(count[::-1])[::-1] - deaths
    factors = 1 - np.divide(censored, exposed, out=np.zeros_like(censored), where=exposed > 0)
    survival = np.cumprod(factors)

    def at(x, side='right'):
        indices = np.searchsorted(times, np.asarray(x), side=side) - 1
        return np.where(indices < 0, 1., survival[np.maximum(indices, 0)])
    return at


def ipcw(time, event, event_side='right'):
    t, e = np.asarray(time, float), np.asarray(event, int)
    dead, alive = (t <= 12) & (e == 1), t > 12
    G = censoring(t, e)
    weights = np.zeros(len(t))
    weights[dead] = 1 / G(t[dead], side=event_side)
    weights[alive] = 1 / G(12.)
    return weights, dead.astype(float)


def metrics(time, event, risk):
    """IPCW Brier, cumulative/dynamic AUC and Uno concordance at 12 months."""
    t, e = np.asarray(time, float), np.asarray(event, int)
    r = np.clip(np.asarray(risk, float), 1e-6, 1 - 1e-6)
    weights, y = ipcw(t, e)
    cases, controls = y == 1, t > 12
    # Pairwise IPCW AUC: a case has greater risk than a known survivor, half credit on ties.
    rc = r[controls]
    differences = r[cases, None] - rc[None, :]
    ordered = (differences > 1e-8) + .5 * (np.abs(differences) <= 1e-8)
    auc = np.sum(weights[cases] * ordered.sum(axis=1)) / (weights[cases].sum() * controls.sum())
    numerator = denominator = 0.
    # Uno: event patient compared with later observations and same-time censored patients.
    for i in np.flatnonzero((e == 1) & (t < 12)):
        eligible = (t > t[i]) | ((t == t[i]) & (e == 0))
        delta = r[i] - r[eligible]
        wi = weights[i] ** 2
        numerator += wi * (np.sum(delta > 1e-8) + .5 * np.sum(np.abs(delta) <= 1e-8))
        denominator += wi * eligible.sum()
    return dict(brier=float(np.mean(weights * (y - r) ** 2)), auc=float(auc),
                cindex=float(numerator / denominator), mean_risk=float(r.mean()))


def fit_logistic(X, y, weights=None, offset=None):
    """Unpenalised Newton fit and model-based inverse-Hessian standard errors."""
    w = np.ones(len(y)) if weights is None else weights
    off = np.zeros(len(y)) if offset is None else offset
    beta = np.zeros(X.shape[1])
    for _ in range(100):
        p = expit(X @ beta + off)
        information = X.T @ ((w * p * (1 - p))[:, None] * X)
        step = np.linalg.solve(information, X.T @ (w * (y - p)))
        beta += step
        if np.max(np.abs(step)) < 1e-10:
            break
    else:
        raise RuntimeError('Logistic fit did not converge')
    p = expit(X @ beta + off)
    information = X.T @ ((w * p * (1 - p))[:, None] * X)
    return beta, np.sqrt(np.diag(np.linalg.inv(information)))


def prediction_checks():
    columns = ['era', 'test_era', 'time', 'event', 'cancer_type']
    landmark = pd.read_parquet(DATA / 'landmark.parquet', columns=columns)
    assert landmark.index.is_unique
    train, test = landmark[~landmark.test_era], landmark[landmark.test_era]
    check('landmark total', len(landmark), 21598, 0)
    check('training patients', len(train), 15595, 0)
    check('test patients', len(test), 6003, 0)
    check('train-test patient overlap', len(train.index.intersection(test.index)), 0, 0)
    check('test era is IMPACT505', test.era.eq('IMPACT505').sum(), len(test), 0)
    t, e = test.time.to_numpy(float), test.event.to_numpy(int)
    for name, actual, expected in [('test deaths within horizon', ((t <= 12) & (e == 1)).sum(), 889),
                                   ('test known survivors', (t > 12).sum(), 2944),
                                   ('test censored before horizon', ((t <= 12) & (e == 0)).sum(), 2170)]:
        check(name, actual, expected, 0)
    candidates = {'XGBoost (champion)': 'xgb_landmark', 'Elastic-net Cox': 'cox_landmark',
                  'Neural network': 'nn_landmark', 'XGBoost, day 0': 'xgb_day0',
                  'Kaplan-Meier by type': 'km'}
    reference = pd.read_csv(RESULTS / 'backtest_overall.csv').set_index('candidate')
    estimates, predictions = [], {}
    own_weights, y = ipcw(t, e, event_side='left')
    for name, suffix in candidates.items():
        saved = pd.read_parquet(PRED / f'test_{suffix}.parquet')
        assert saved.index.is_unique and set(saved.index) == set(test.index)
        r = saved.risk.reindex(test.index).to_numpy()
        assert np.isfinite(r).all() and ((r >= 0) & (r <= 1)).all()
        predictions[name] = r
        value = metrics(t, e, r)
        for key in value:
            check(f'test {name}: {key}', value[key], reference.loc[name, key])
        flag = r >= .25
        value['flagged'] = flag.mean()
        value['Brier (own weights)'] = np.mean(own_weights * (y - r) ** 2)
        value['decision loss per 100'] = 100 * np.mean(own_weights * (3 * y * ~flag + (1 - y) * flag))
        value['observed risk'] = 1 - km(t, e, 12)['S']
        value['skill'] = 1 - value['brier'] / reference.loc['Kaplan-Meier by type', 'brier']
        for key in ['flagged', 'Brier (own weights)', 'decision loss per 100', 'observed risk', 'skill']:
            check(f'test {name}: {key}', value[key], reference.loc[name, key])
        estimates.append({'candidate': name, **value})
    pd.DataFrame(estimates).to_csv(OUT / 'independent_test_metrics.csv', index=False)
    print('Independent test metrics calculated.', flush=True)

    # Five-fold CV recomputed from all 14 saved OOF files, using reconstructed patient folds.
    status = np.where((train.time <= 12) & train.event.eq(1), 1., np.where(train.time > 12, 0., -1.))
    strata = train.cancer_type + '|' + train.era + '|' + pd.Series(status, index=train.index).astype(str)
    small = strata.map(strata.value_counts()) < 5
    strata = strata.where(~small, train.cancer_type + '|small')
    folds = list(StratifiedKFold(5, shuffle=True, random_state=42).split(np.zeros(len(train)), strata))
    cv = pd.read_csv(RESULTS / 'cv_table.csv')
    cv_rows = []
    prefixes = {'Elastic-net Cox': 'cox', 'Neural network': 'nn', 'XGBoost': 'xgb', 'XGBoost (Cox loss)': 'xgb',
                'Kaplan-Meier by type': 'km'}
    for row in cv.to_dict('records'):
        suffix = 'km' if row['features'] == 'km' else prefixes[row['model']] + '_' + row['features']
        saved = pd.read_parquet(PRED / f'oof_{suffix}.parquet')
        assert saved.index.is_unique and set(saved.index) == set(train.index)
        risks = saved.risk.reindex(train.index).to_numpy()
        fold_metrics = [metrics(train.time.iloc[v].to_numpy(), train.event.iloc[v].to_numpy(), risks[v]) for _, v in folds]
        mean = {k: np.mean([m[k] for m in fold_metrics]) for k in fold_metrics[0]}
        for key, label in [('brier', 'Brier'), ('auc', 'AUC'), ('cindex', 'C-index'), ('mean_risk', 'mean risk')]:
            check(f'CV {row["model"]}/{row["features"]}: {label}', mean[key], row[label])
        check(f'CV {row["model"]}/{row["features"]}: Brier SE',
              np.std([m['brier'] for m in fold_metrics], ddof=1) / np.sqrt(5), row['Brier SE'])
        cv_rows.append(dict(model=row['model'], features=row['features'], **mean))
    pd.DataFrame(cv_rows).to_csv(OUT / 'independent_cv_metrics.csv', index=False)
    print('Independent CV metrics calculated for all 14 candidate/feature combinations.', flush=True)

    r = predictions['XGBoost (champion)']
    known = own_weights > 0
    logit = np.log(r[known] / (1 - r[known]))
    beta, se = fit_logistic(np.column_stack([np.ones(known.sum()), logit]), y[known], own_weights[known])
    intercept, ise = fit_logistic(np.ones((known.sum(), 1)), y[known], own_weights[known], logit)
    ref = pd.read_csv(RESULTS / 'backtest_calibration.csv').iloc[0]
    for key, value in {'slope': beta[1], 'slope SE': se[1], 'intercept (slope fixed at 1)': intercept[0], 'intercept SE': ise[0]}.items():
        check('calibration ' + key, value, ref[key], 1e-6)
    bias = pd.read_csv(RESULTS / 'backtest_bias_by_type.csv').set_index('cancer_type')
    for cancer, group in test.groupby('cancer_type'):
        mask = test.cancer_type.eq(cancer).to_numpy()
        observed = 1 - km(t[mask], e[mask], 12)['S']
        check(cancer + ' observed test risk', observed, bias.loc[cancer, 'observed'])
        check(cancer + ' risk bias', r[mask].mean() - observed, bias.loc[cancer, 'bias'])

    # The report's paired bootstrap holds the originally estimated censoring weights fixed.
    rng = np.random.default_rng(42)
    indices = rng.integers(0, len(t), size=(1000, len(t)))
    comp = pd.read_csv(RESULTS / 'backtest_comparisons.csv').set_index('champion vs')
    champ_loss = own_weights * (y - r) ** 2
    raw_p = []
    for name in ['Elastic-net Cox', 'Neural network', 'XGBoost, day 0', 'Kaplan-Meier by type']:
        differences = own_weights * (y - predictions[name]) ** 2 - champ_loss
        boot = differences[indices].mean(axis=1)
        p = max(min(1., 2 * min(np.mean(boot <= 0), np.mean(boot >= 0))), .001)
        raw_p.append(p)
        for key, value in {'Brier gain': differences.mean(), 'lo': np.quantile(boot, .025), 'hi': np.quantile(boot, .975), 'p': p}.items():
            check(f'paired comparison {name}: {key}', value, comp.loc[name, key])
    adjusted = np.empty(4)
    running = 0.
    for k, i in enumerate(np.argsort(raw_p)):
        running = max(running, min(1., (4 - k) * raw_p[i]))
        adjusted[i] = running
    for i, name in enumerate(comp.index):
        check('Holm p ' + name, adjusted[i], comp.loc[name, 'p (Holm)'])

    # Calibration groups and individual interval widths, without refitting their 50 models.
    decile = pd.qcut(r, 10, labels=False)
    cal = pd.read_csv(RESULTS / 'uncertainty_calibration.csv').set_index('group')
    for k in range(10):
        m = decile == k
        value = km(t[m], e[m], 12, z=1.644854)
        for key, actual in {'patients': m.sum(), 'predicted': r[m].mean(), 'observed': 1 - value['S'],
                            'observed 90% lo': 1 - value['hi'], 'observed 90% hi': 1 - value['lo']}.items():
            check(f'calibration group {k+1}: {key}', actual, cal.loc[k+1, key])
    check('calibration groups covering champion mean', cal.inside.sum(), 7, 0)
    check('refit mean intervals covering observed risk', cal['observed inside refit interval'].sum(), 1, 0)
    intervals = pd.read_parquet(PRED / 'test_xgb_intervals.parquet').reindex(test.index)
    assert np.allclose(intervals.risk, r)
    assert intervals.lo90.between(0, 1).all() and intervals.hi90.between(0, 1).all()
    assert (intervals.lo90 <= intervals.hi90).all()
    disagreement = pd.read_csv(RESULTS / 'uncertainty_models.csv').set_index('model')
    for name in disagreement.index:
        alt = predictions[name]
        for key, actual in {'correlation with champion': np.corrcoef(alt, r)[0, 1],
                            'median |difference|': np.median(np.abs(alt-r)),
                            '90th pct |difference|': np.quantile(np.abs(alt-r), .9),
                            'decision differs': np.mean((alt >= .25) != (r >= .25))}.items():
            check('model uncertainty ' + name + ': ' + key, actual, disagreement.loc[name, key])
    widths = intervals.hi90 - intervals.lo90
    summary = {'interval_median_width_by_risk_band': {str(k):float(v) for k,v in widths.groupby(pd.cut(r,[0,.1,.25,.5,1.])).median().items()},
               'threshold_sensitivity': {str(ratio): float(np.mean((r >= 1/(ratio+1)) != (r >= .25))) for ratio in [2,3,4]}}
    (OUT / 'uncertainty_recalculation.json').write_text(json.dumps(summary, indent=2))
    print('Calibration, pairwise bootstrap, uncertainty summaries and decision rates recalculated.', flush=True)


def survival_checks():
    patients = pd.read_parquet(DATA / 'patients.parquet')
    check('original patient count', len(patients), 24950, 0)
    patients = patients[patients.in_study]
    check('analysis population', len(patients), 24948, 0)
    reference = pd.read_csv(RESULTS / 'survival_by_cancer_type.csv').set_index('cancer_type')
    rng = np.random.default_rng(42)
    values = []
    for cancer, group in patients.groupby('cancer_type'):
        t, e = group.os_months.to_numpy(), group.event.to_numpy()
        estimate = km(t, e, 24)
        estimate.update(n=len(group), deaths=e.sum())
        draws = []
        for i in rng.integers(0, len(group), size=(1000, len(group))):
            draws.append(km(t[i], e[i], 24)['S'])
        estimate['se_bootstrap'] = np.std(draws, ddof=1)
        standardised = variance = 0.
        for _, era in group.groupby('era'):
            v = km(era.os_months.to_numpy(), era.event.to_numpy(), 24)
            share = len(era) / len(group)
            standardised += share * v['S']
            variance += share ** 2 * v['se'] ** 2
        estimate.update(S_era_standardised=standardised, se_era_standardised=np.sqrt(variance))
        for key, value in estimate.items():
            check('survival ' + cancer + ': ' + key, value, reference.loc[cancer, key])
        values.append(dict(cancer_type=cancer, **estimate))
        print('Recalculated 24-month survival and 1,000 bootstrap draws:', cancer, flush=True)
    pd.DataFrame(values).to_csv(OUT / 'independent_survival.csv', index=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('part', choices=['prediction', 'survival'])
    args = parser.parse_args()
    {'prediction': prediction_checks, 'survival': survival_checks}[args.part]()
    table = pd.DataFrame(CHECKS)
    table.to_csv(OUT / f'{args.part}_checks.csv', index=False)
    failed = table[~table.passed]
    print(f'{args.part}: {len(table)} comparisons; {len(failed)} outside tolerance.', flush=True)
    if len(failed):
        print(failed.to_string(index=False), flush=True)
        raise SystemExit(1)
