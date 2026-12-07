"""Fixed-bin calibration and model-based ordinal prediction ranges."""

import numpy as np

from evs_assure.statistics import interval, loss_columns, stratified_means


def validate(y, probabilities):
    y = np.asarray(y)
    p = np.asarray(probabilities, dtype=float)
    if y.ndim != 1 or not len(y) or not np.isin(y, np.arange(1, 11)).all():
        raise ValueError("Targets must be nonempty integer scores 1-10.")
    loss_columns(y, p)
    return y.astype(int), p


def bin_ids(probabilities, edges):
    p = np.asarray(probabilities, dtype=float)
    edges = np.asarray(edges, dtype=float)
    if (edges.ndim != 1 or len(edges) < 2 or edges[0] != 0 or edges[-1] != 1
            or not (np.diff(edges) > 0).all()):
        raise ValueError("Bin edges must increase strictly from 0 to 1.")
    if not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("Bin inputs must be finite probabilities.")
    return np.searchsorted(edges[1:-1], p, side="right")


def reliability_rows(y_binary, probabilities, edges, minimum_n=30):
    """Keep empty bins explicit and use every nonempty bin in ECE."""
    event = np.asarray(y_binary)
    p = np.asarray(probabilities, dtype=float)
    if (event.shape != p.shape or event.ndim != 1 or not len(event)
            or not np.isin(event, [0, 1]).all()):
        raise ValueError("Aligned nonempty binary outcomes are required.")
    ids = bin_ids(p, edges)
    rows = []
    for b in range(len(edges) - 1):
        mask = ids == b
        n = int(mask.sum())
        predicted = float(p[mask].mean()) if n else None
        observed = float(event[mask].mean()) if n else None
        rows.append({"bin": b, "lower": float(edges[b]), "upper": float(edges[b+1]),
                     "n": n, "predicted": predicted, "observed": observed,
                     "gap": observed - predicted if n else None,
                     "plotted": bool(n >= minimum_n), "observed_low": None,
                     "observed_high": None})
    ece = sum(r["n"] * abs(r["gap"]) for r in rows if r["n"]) / len(p)
    return rows, float(ece)


def prediction_ranges(y, probabilities, lower=.05, upper=.95):
    y, p = validate(y, probabilities)
    if not 0 < lower < upper < 1:
        raise ValueError("Quantiles must satisfy 0 < lower < upper < 1.")
    cumulative = p.cumsum(axis=1)
    lo = np.minimum((cumulative < lower).sum(axis=1) + 1, 10)
    hi = np.minimum((cumulative < upper).sum(axis=1) + 1, 10)
    scores = np.arange(1, 11)
    mass = (p * ((scores >= lo[:, None]) & (scores <= hi[:, None]))).sum(axis=1)
    return {"lower": lo, "upper": hi, "covered": ((y >= lo) & (y <= hi)).astype(float),
            "span": (hi - lo).astype(float), "model_mass": mass}


def analyse_group(y, probabilities, countries, *, edges, repetitions, seed, minimum_n=30):
    y, p = validate(y, probabilities)
    countries = np.asarray(countries)
    if countries.shape != y.shape or repetitions < 2:
        raise ValueError("Aligned countries and at least two resamples are required.")
    high = p[:, 6:].sum(axis=1).clip(0, 1)
    event = (y >= 7).astype(float)
    bins, ece = reliability_rows(event, high, edges, minimum_n)
    indicators = np.eye(len(edges)-1)[bin_ids(high, edges)]
    ranges = prediction_ranges(y, p)
    losses = loss_columns(y, p)
    columns = {"brier": losses["high_brier"], "log_loss": losses["log_loss"],
               "rps": losses["rps"], "coverage": ranges["covered"],
               "span": ranges["span"], "model_mass": ranges["model_mass"],
               "predicted_high": high, "observed_high": event,
               "high_gap": event-high}
    matrix = np.column_stack([indicators, indicators*high[:, None],
                              indicators*event[:, None], *columns.values()])
    boot = stratified_means(matrix, countries, repetitions, seed)
    k = len(edges)-1
    result = {"n": len(y), "countries": len(np.unique(countries)),
              "ece": {"estimate": ece, "interval": interval(np.abs(boot[:, 2*k:3*k]-boot[:, k:2*k]).sum(axis=1))}}
    for index, (name, values) in enumerate(columns.items(), start=3*k):
        result[name] = {"estimate": float(values.mean()), "interval": interval(boot[:, index])}
    for b, row in enumerate(bins):
        if row["plotted"]:
            nonempty = boot[:, b] > 0
            lo, hi = interval(boot[nonempty, 2*k+b]/boot[nonempty, b])
            row.update(observed_low=lo, observed_high=hi)
    classes = []
    class_bins = []
    for score in range(1, 11):
        rows, value = reliability_rows((y == score).astype(int), p[:, score-1], edges, minimum_n)
        classes.append({"score": score, "n": int((y == score).sum()), "ece": value,
                        "predicted": float(p[:, score-1].mean()),
                        "observed": float((y == score).mean())})
        class_bins.extend({"score": score, **row} for row in rows)
    result["macro_class_ece"] = float(np.mean([r["ece"] for r in classes]))
    return result, bins, classes, class_bins
