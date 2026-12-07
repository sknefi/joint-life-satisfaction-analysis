"""Pre-specified paired resampling and auxiliary calibration diagnostics."""

import numpy as np
from scipy import stats


def interval(values):
    low, high = np.quantile(values, [.025, .975])
    return [float(low), float(high)]


def stratified_means(values, strata, repetitions, seed):
    """Resample the same rows for every column; retain each country's size.

    These are conditional iid-within-country intervals, not a reconstruction
    of unavailable national survey strata/PSUs. No models are refitted.
    """
    values = np.asarray(values, dtype=float)
    if values.ndim == 1:
        values = values[:, None]
    strata = np.asarray(strata)
    if not len(values) or len(strata) != len(values) or not np.isfinite(values).all():
        raise ValueError("Finite values and aligned nonempty strata are required.")
    rng = np.random.default_rng(seed)
    result = np.zeros((repetitions, values.shape[1]))
    for label in np.unique(strata):
        block = values[strata == label]
        for start in range(0, repetitions, 32):
            stop = min(start + 32, repetitions)
            take = rng.integers(len(block), size=(stop - start, len(block)))
            result[start:stop] += block[take].sum(axis=1)
    return result / len(values)


def centered_pvalue(observed, bootstrap):
    """Approximate two-sided test of zero using the centered bootstrap law."""
    deviation = np.asarray(bootstrap) - observed
    return float((1 + np.count_nonzero(np.abs(deviation) >= abs(observed))) /
                 (len(deviation) + 1))


def holm(pvalues):
    p = np.asarray(pvalues, dtype=float)
    if not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("p-values must be finite probabilities.")
    order = np.argsort(p)
    adjusted = np.maximum.accumulate((len(p) - np.arange(len(p))) * p[order])
    result = np.empty_like(p)
    result[order] = np.minimum(adjusted, 1.)
    return result.tolist()


def loss_columns(y, probabilities):
    y = np.asarray(y, dtype=int)
    p = np.asarray(probabilities, dtype=float)
    if p.shape != (len(y), 10) or not np.isfinite(p).all() or (p < 0).any():
        raise ValueError("Expected finite, nonnegative n x 10 probabilities.")
    if not np.allclose(p.sum(axis=1), 1.) or not np.isin(y, np.arange(1, 11)).all():
        raise ValueError("Invalid probability sums or target classes.")
    median = np.minimum((p.cumsum(axis=1) < .5).sum(axis=1) + 1, 10)
    mean = p @ np.arange(1, 11)
    cumulative = p.cumsum(axis=1)[:, :-1]
    observed = y[:, None] <= np.arange(1, 10)
    return {
        "mae": np.abs(y - median),
        "log_loss": -np.log(np.clip(p[np.arange(len(y)), y - 1], 1e-15, 1)),
        "rps": np.mean((cumulative - observed) ** 2, axis=1),
        "high_brier": (p[:, 6:].sum(axis=1) - (y >= 7)) ** 2,
        "mean_bias": y - mean,
        "median_residual": y - median,
        "median": median,
        "mean": mean,
    }


def mz_regression(y, predicted_mean, countries):
    """Numeric-mean diagnostic, country-cluster CR1, approximate joint F test."""
    y, mean = np.asarray(y, float), np.asarray(predicted_mean, float)
    countries = np.asarray(countries)
    design = np.column_stack((np.ones(len(y)), mean))
    if len(np.unique(countries)) < 3 or np.linalg.matrix_rank(design) < 2:
        raise ValueError("MZ requires at least three clusters and varying forecasts.")
    beta = np.linalg.lstsq(design, y, rcond=None)[0]
    residual = y - design @ beta
    bread = np.linalg.inv(design.T @ design)
    meat = np.zeros((2, 2))
    groups = np.unique(countries)
    for label in groups:
        mask = countries == label
        score = design[mask].T @ residual[mask]
        meat += np.outer(score, score)
    correction = len(groups) / (len(groups) - 1) * (len(y) - 1) / (len(y) - 2)
    covariance = correction * bread @ meat @ bread
    se = np.sqrt(np.maximum(np.diag(covariance), 0))
    delta = beta - [0., 1.]
    f_stat = float(delta @ np.linalg.pinv(covariance) @ delta / 2)
    p = float(stats.f.sf(f_stat, 2, len(groups) - 1))
    critical = stats.t.ppf(.975, len(groups) - 1)
    return {"intercept": float(beta[0]), "slope": float(beta[1]),
            "standard_errors": se.tolist(),
            "intervals": np.column_stack((beta - critical * se, beta + critical * se)).tolist(),
            "joint_f": f_stat, "p_raw": p, "clusters": len(groups),
            "covariance": covariance.tolist(),
            "scope": "Auxiliary numeric expectation; CR1 country clusters, approximate F(2,G-1)."}


def upper_status(value, green, amber):
    return "green" if value <= green else ("amber" if value <= amber else "red")


def comparison_status(gain, adjusted_p, margin=.05, alpha=.05):
    if adjusted_p < alpha and gain >= margin:
        return "green"
    if adjusted_p < alpha and gain <= -margin:
        return "red"
    return "amber"
