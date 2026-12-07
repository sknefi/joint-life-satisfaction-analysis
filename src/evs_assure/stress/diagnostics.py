"""Training support and frozen-model checks on invented profiles only."""

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from evs_model.cli import predict_frame
from evs_model.config import CORE
from evs_model.data import clean_features
from evs_model.models import median_predictions
from evs_assure.uncertainty.calibration import prediction_ranges, validate


def load_training_predictors(source, manifest_path, expected_rows):
    manifest = pd.read_csv(manifest_path, usecols=["uniqid", "partition"])
    if manifest.uniqid.isna().any() or manifest.uniqid.duplicated().any():
        raise ValueError("Split IDs must be unique and nonmissing.")
    train_ids = manifest.loc[manifest.partition.eq("train"), "uniqid"]
    if len(train_ids) != expected_rows:
        raise ValueError("Training count differs from the original split.")
    # Predicate and projection exclude all holdout rows and every target column.
    raw = pq.read_table(source, columns=["uniqid", *CORE],
                        filters=[("uniqid", "in", train_ids.tolist())]).to_pandas()
    if (len(raw) != expected_rows or raw.uniqid.duplicated().any()
            or set(raw.uniqid) != set(train_ids)):
        raise ValueError("Source and training manifest IDs differ.")
    return clean_features(raw)


def training_support(X):
    if X.empty or tuple(X.columns) != CORE:
        raise ValueError("Expected nonempty training predictors in original feature order.")
    rows = []
    for field in CORE:
        valid = X[field].dropna()
        values = sorted(valid.unique().tolist())
        rows.append({"field": field, "nonmissing_n": len(valid), "missing_n": int(X[field].isna().sum()),
                     "minimum": float(valid.min()) if field == "X003" and len(valid) else None,
                     "maximum": float(valid.max()) if field == "X003" and len(valid) else None,
                     "p01": float(valid.quantile(.01)) if field == "X003" and len(valid) else None,
                     "p99": float(valid.quantile(.99)) if field == "X003" and len(valid) else None,
                     "categories": values if field != "X003" else [],
                     "note": "82 is the 82+ top-coded group, not exact age." if field == "X003" else "Observed training categories only; missingness counted separately."})
    return rows


def context_count(X, profile):
    """Coarse overlap diagnostic, not support for the full joint covariate vector."""
    mask = X.cntry_AN.eq(profile["cntry_AN"]) & X.X028.eq(profile["X028"])
    income = profile["X047E_EVS5"]
    mask &= X.X047E_EVS5.isna() if pd.isna(income) else X.X047E_EVS5.eq(income)
    return int(mask.sum())


def probability_summary(p):
    p = np.asarray(p, float)
    # A dummy class only validates the distribution; it is never scored as truth.
    validate(np.ones(len(p), dtype=int), p)
    ranges = prediction_ranges(np.ones(len(p), dtype=int), p)
    return [{"median": int(median_predictions(p)[i]),
             "expected_score": float(p[i] @ np.arange(1, 11)),
             "probability_high": float(p[i, 6:].sum()),
             "range_lower": int(ranges["lower"][i]), "range_upper": int(ranges["upper"][i]),
             "model_mass": float(ranges["model_mass"][i]),
             **{f"p_{j+1}": float(p[i, j]) for j in range(10)}} for i in range(len(p))]


def case_frame(reference, changes=None, drop=()):
    values = {**reference, **(changes or {})}
    return pd.DataFrame([values]).drop(columns=list(drop))


def evaluate_profiles(bundle, X, plan):
    if tuple(bundle["features"]) != CORE or sorted(X.cntry_AN.unique()) != sorted(bundle["countries"]):
        raise ValueError("Training inputs and champion country/features differ.")
    reference = plan["reference_profile"]
    rows, input_rows, broken = [], [], []
    for name, changes, internal in (("reference", {}, False),
            (plan["stress"]["name"], plan["stress"]["changes"], False),
            (plan["outside_support"]["name"], plan["outside_support"]["changes"], True)):
        frame = case_frame(reference, changes)
        if internal:
            try:
                predict_frame(bundle, frame)
            except ValueError as error:
                if "Unsupported countries" not in str(error):
                    raise
                public_status, message = "rejected", str(error)
            else:
                raise ValueError("The unsupported-country guard unexpectedly accepted the case.")
            # Explicit research-only path, never a fallback in the public API.
            cleaned = clean_features(frame, strict=True)
            p = bundle["estimator"].predict_proba(cleaned)
        else:
            result = predict_frame(bundle, frame)
            p = result[[f"p_{j}" for j in range(1, 11)]].to_numpy()
            public_status, message = "accepted", "Schema valid; research-use restrictions still apply."
        values = frame.iloc[0].to_dict()
        input_rows.append({"case": name, **values})
        rows.append({"case": name, "public_status": public_status, "message": message,
                     "training_context_n": context_count(X, values), **probability_summary(p)[0]})
    for item in plan["broken_inputs"]:
        frame = case_frame(reference, item.get("changes"), item.get("drop", ()))
        try:
            result = predict_frame(bundle, frame)
        except ValueError as error:
            if item["expected"] != "rejected":
                raise
            broken.append({"case": item["name"], "status": "rejected", "expected": item["expected"],
                           "message": str(error), "median": None, "probability_high": None,
                           "range_lower": None, "range_upper": None})
        else:
            if item["expected"] != "accepted_missing":
                raise ValueError(f"Invalid case was accepted: {item['name']}")
            p = result[[f"p_{j}" for j in range(1, 11)]].to_numpy()
            summary = probability_summary(p)[0]
            broken.append({"case": item["name"], "status": "accepted_missing", "expected": item["expected"],
                           "message": "Accepted via fitted missing category; manual review is recommended, not an existing API warning.",
                           "median": summary["median"], "probability_high": summary["probability_high"],
                           "range_lower": summary["range_lower"], "range_upper": summary["range_upper"]})
            values = frame.iloc[0].to_dict()
            input_rows.append({"case": item["name"], **values})
            rows.append({"case": item["name"], "public_status": "accepted_missing",
                         "message": broken[-1]["message"], "training_context_n": context_count(X, values), **summary})
    other = {**reference, "cntry_AN": plan["outside_support"]["unknown_encoding_comparison"]}
    outside = {**reference, **plan["outside_support"]["changes"]}
    if other["cntry_AN"] in bundle["countries"] or outside["cntry_AN"] in bundle["countries"]:
        raise ValueError("Outside-support country was seen during training.")
    pair = clean_features(pd.DataFrame([outside, other]), strict=True)
    encoded = bundle["estimator"].named_steps["encode"].transform(pair)
    predicted = bundle["estimator"].predict_proba(pair)
    unknown = {"countries": [outside["cntry_AN"], other["cntry_AN"]],
               "identical_encoded_profiles": bool(np.array_equal(encoded[0], encoded[1])),
               "identical_predictions": bool(np.array_equal(predicted[0], predicted[1])),
               "maximum_probability_difference": float(np.max(np.abs(predicted[0]-predicted[1]))),
               "meaning": "Unseen countries get all-zero country indicators, not a learned country-specific effect. Diagnostic predictions are unsupported."}
    return rows, input_rows, broken, unknown
