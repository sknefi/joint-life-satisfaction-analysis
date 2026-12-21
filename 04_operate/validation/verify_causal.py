"""Recalculate treatment comparison with an independent logistic and weighted Cox solver."""
import json

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.special import expit

from verify_numbers import CHECKS, DATA, OUT, RESULTS, check, fit_logistic, km


def design(d, pdl1=True, calendar=False):
    # These are the submitted, pre-specified confounder definitions; fitting is independent.
    columns = [d.era.eq('IMPACT505'), d.cancer_type_detailed.eq('Lung Squamous Cell Carcinoma'),
               d.cancer_type_detailed.eq('Lung Adenocarcinoma'), d.sex.eq('Male'), d.race.eq('White'),
               d.never_smoker.fillna(d.never_smoker.mean()), d.tz_ecog.eq(0), d.tz_ecog.ge(2), d.tz_ecog.isna()]
    if pdl1:
        columns += [d.tz_pdl1_positive.eq(1), d.tz_pdl1_positive.isna()]
    columns += [d['tz_site_' + s] for s in ['cns_brain', 'liver', 'bone']]
    columns += [d.tz_n_sites, np.log1p(d.tmb)]
    columns += [d['mut_' + gene].fillna(0) for gene in ['KRAS', 'STK11', 'KEAP1', 'TP53']]
    columns += [np.log1p(d.dx_to_seq_days.clip(lower=0).fillna(d.dx_to_seq_days.median()))]
    if calendar:
        number = d.index.str.extract(r'P-(\d+)', expand=False).astype(float).to_numpy() / 10000
        number -= number.mean()
        columns += [number, number ** 2]
    return np.column_stack([np.ones(len(d)), *columns]).astype(float)


def cox_hr(time, event, treatment, weights):
    """One-coefficient weighted partial likelihood with Efron ties, solved at score=0."""
    time = np.minimum(time, 24.)
    # The caller already truncated the event indicator, including deaths exactly at 24 months.
    event = np.asarray(event, bool)
    times, inverse = np.unique(time, return_inverse=True)
    size = len(times)
    arm_total = [np.bincount(inverse, weights=weights * (treatment == arm), minlength=size) for arm in [0, 1]]
    arm_risk = [np.cumsum(x[::-1])[::-1] for x in arm_total]
    arm_deaths = [np.bincount(inverse, weights=weights * event * (treatment == arm), minlength=size) for arm in [0, 1]]
    counts = np.bincount(inverse, weights=event, minlength=size).astype(int)
    at = np.repeat(np.flatnonzero(counts), counts[counts > 0])
    fractions = np.concatenate([np.arange(m) / m for m in counts[counts > 0]])
    average_weight = np.repeat((arm_deaths[0] + arm_deaths[1])[counts > 0] / counts[counts > 0], counts[counts > 0])

    def score(beta):
        relative = np.exp(beta)
        denominator = arm_risk[0][at] + relative * arm_risk[1][at]
        denominator -= fractions * (arm_deaths[0][at] + relative * arm_deaths[1][at])
        numerator = relative * (arm_risk[1][at] - fractions * arm_deaths[1][at])
        return arm_deaths[1].sum() - np.sum(average_weight * numerator / denominator)
    return float(np.exp(brentq(score, -10., 10., xtol=1e-12)))


def estimate(d, kind='ate', pdl1=True, trim=None, calendar=False):
    X, A = design(d, pdl1, calendar), d.treated.to_numpy(float)
    beta, _ = fit_logistic(X, A)
    propensity = expit(X @ beta)
    if kind == 'ate':
        weights = np.where(A == 1, A.mean() / propensity, (1 - A.mean()) / (1 - propensity))
    else:
        weights = np.where(A == 1, 1 - propensity, propensity)
    if trim is not None:
        weights = np.clip(weights, *np.percentile(weights, [trim, 100 - trim]))
    t, e = d.time.to_numpy(float), d.event.to_numpy(int)
    S = [km(t[A == arm], e[A == arm], 24., weights[A == arm])['S'] for arm in [0, 1]]
    hr = cox_hr(t, ((e == 1) & (t <= 24)).astype(int), A, weights)
    smds, ess = [], []
    for arm in [0, 1]:
        w = weights[A == arm]
        ess.append(w.sum() ** 2 / (w @ w))
    for x in X[:, 1:].T:
        means = [np.average(x[A == a], weights=weights[A == a]) for a in [0, 1]]
        variances = [np.average((x[A == a] - means[a]) ** 2, weights=weights[A == a]) for a in [0, 1]]
        smds.append(abs(means[1] - means[0]) / np.sqrt(np.mean(variances)) if sum(variances) > 0 else 0.)
    return dict(S1=S[1], S0=S[0], diff=S[1] - S[0], hr=hr,
                max_smd_weighted=max(smds), ess=f'{ess[1]:.0f}/{ess[0]:.0f}',
                n=f'{int(A.sum())}/{int((1-A).sum())}', w_max=float(weights.max()))


if __name__ == '__main__':
    d = pd.read_parquet(DATA / 'causal.parquet')
    d = d[d.eligible]
    check('causal immunotherapy patients', d.treated.sum(), 470, 0)
    check('causal chemotherapy patients', (1 - d.treated).sum(), 186, 0)
    day42 = d[d.time > 42 / 30.4375].copy()
    day42['treated'] = day42.days_to_immuno.le(42).astype(int)
    day42['time'] -= 42 / 30.4375
    analyses = {
        'primary (stabilised IPTW)': (d, {}),
        'without PD-L1': (d, {'pdl1': False}),
        'truncated weights 1/99 %': (d, {'trim': 1}),
        'overlap weights': (d, {'kind': 'overlap'}),
        'immuno + chemo vs chemo': (d[(d.treated == 0) | d.immuno_with_chemo], {}),
        'strategy by day 42': (day42, {}),
        'calendar proxy': (d, {'calendar': True}),
        'calendar proxy, overlap weights': (d, {'calendar': True, 'kind': 'overlap'}),
    }
    reference = pd.read_csv(RESULTS / 'causal_estimates.csv', index_col=0)
    rows = []
    for label, (patients, options) in analyses.items():
        result = estimate(patients, **options)
        assert result['ess'] == reference.loc[label, 'ess'], label
        assert result['n'] == reference.loc[label, 'n'], label
        for key in ['S1', 'S0', 'diff', 'max_smd_weighted', 'hr']:
            # Separate solvers: record full differences, allow 1e-4 for the fitted HR.
            # The saved primary HR differs by about 3.5e-5 from the score-equation optimum.
            check(f'{label}: {key}', result[key], reference.loc[label, key], 1e-4 if key == 'hr' else 1e-9)
        rows.append(dict(analysis=label, **result))
        print('Recalculated treatment comparison:', label, flush=True)
    rng = np.random.default_rng(42)
    draws = []
    for i in range(1000):
        result = estimate(d.iloc[rng.integers(0, len(d), len(d))])
        draws.append((result['diff'], np.log(result['hr'])))
        if (i + 1) % 250 == 0:
            print('Primary treatment bootstrap:', i + 1, '/ 1000', flush=True)
    draws = np.array(draws)
    diff_interval = np.quantile(draws[:, 0], [.025, .975])
    hr_interval = np.exp(np.quantile(draws[:, 1], [.025, .975]))
    for name, actual in [('diff_ci', diff_interval), ('hr_ci', hr_interval)]:
        expected = json.loads(reference.loc['primary (stabilised IPTW)', name])
        for side in range(2):
            check('primary bootstrap ' + name + f'[{side}]', actual[side], expected[side], 1e-6)
    pd.DataFrame(rows).to_csv(OUT / 'independent_treatment_comparisons.csv', index=False)
    pd.DataFrame(CHECKS).to_csv(OUT / 'causal_checks.csv', index=False)
    (OUT / 'primary_bootstrap.json').write_text(json.dumps(dict(diff_ci=diff_interval.tolist(), hr_ci=hr_interval.tolist()), indent=2))
    failed = [c for c in CHECKS if not c['passed']]
    print(f'Causal: {len(CHECKS)} comparisons; {len(failed)} outside tolerance.', flush=True)
    for row in failed:
        print(row, flush=True)
    if failed:
        raise SystemExit(1)
