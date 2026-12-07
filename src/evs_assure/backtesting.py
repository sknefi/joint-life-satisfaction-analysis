"""One pre-specified evaluation of frozen Develop candidates; no fitting."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from evs_model.audit_analysis import training_inference_frame
from evs_model.data import clean_features, load_source, split_respondents
from evs_model.config import CORE
from .protocol import assets, seal, sha256, write_json
from .statistics import (centered_pvalue, comparison_status, holm, interval,
                         loss_columns, mz_regression, stratified_means, upper_status)

NAMES = ("baseline", "ordinal", "forest", "boosting")
METRICS = ("mae", "log_loss", "rps", "high_brier")


def utc():
    return datetime.now(timezone.utc).isoformat()


def groups(frame, protocol):
    def category(column):
        return frame[column].map(lambda v: str(int(v)) if pd.notna(v) and v >= 0 else "missing").to_numpy()
    age = frame.X003.where(frame.X003.between(18, 82))
    age = pd.cut(age, protocol["groups"]["age_bins"], labels=protocol["groups"]["age_labels"])
    return {"country": frame.cntry_AN.to_numpy(str), "sex": category("X001"),
            "education": category("X025R"), "employment": category("X028"),
            "age": age.astype("string").fillna("missing").to_numpy(str)}


def predictions(models, frame):
    X = clean_features(frame)
    with threadpool_limits(limits=1):
        result = {name: models[name].predict_proba(X) for name in NAMES}
    for name in NAMES:
        if not np.array_equal(models[name].classes_, np.arange(1, 11)):
            raise ValueError(f"Unexpected class ordering: {name}")
        loss_columns(frame.A170.to_numpy(int), result[name])
    return result


def partition_summary(frame, probs, protocol, seed):
    y = frame.A170.to_numpy(int)
    columns = {name: loss_columns(y, probs[name]) for name in NAMES}
    matrix = np.column_stack([columns[name][metric] for name in NAMES for metric in METRICS])
    boots = stratified_means(matrix, frame.cntry_AN.to_numpy(str),
                             protocol["bootstrap"]["repetitions"], seed)
    estimates, rows = {}, []
    for j, name in enumerate(NAMES):
        estimates[name] = {}
        for k, metric in enumerate(METRICS):
            point = float(columns[name][metric].mean())
            ci = interval(boots[:, 4*j+k])
            estimates[name][metric] = {"estimate": point, "interval": ci}
            rows.append({"model": name, "metric": metric, "estimate": point,
                         "low": ci[0], "high": ci[1], "n": len(frame)})
        skill = 1 - estimates[name]["mae"]["estimate"] / estimates["baseline"]["mae"]["estimate"]
        skill_boot = 1 - boots[:, 4*j] / boots[:, 0]
        estimates[name]["skill"] = {"estimate": skill, "interval": interval(skill_boot)}
    return estimates, rows, columns, boots


def subgroup_summary(frame, probs, protocol, seed):
    country = frame.cntry_AN.to_numpy(str)
    columns = {name: loss_columns(frame.A170.to_numpy(int), probs[name]) for name in NAMES}
    rows = []
    for field, labels in groups(frame, protocol).items():
        for value in sorted(np.unique(labels)):
            mask = labels == value
            n = int(mask.sum())
            for name in NAMES:
                loss = columns[name]
                row = {"field": field, "value": value, "model": name, "n": n,
                       "eligible": n >= protocol["groups"]["minimum_n"],
                       "mae": float(loss["mae"][mask].mean()),
                       "mean_bias": float(loss["mean_bias"][mask].mean()),
                       "median_residual_mean": float(loss["median_residual"][mask].mean()),
                       "large_error_fraction": float(np.mean(loss["mae"][mask] >= 4))}
                if name == "boosting" and row["eligible"]:
                    matrix = np.column_stack((loss["mae"][mask], loss["mean_bias"][mask]))
                    b = stratified_means(matrix, country[mask],
                        protocol["bootstrap"]["subgroup_repetitions"], seed + len(rows))
                    row.update(mae_low=interval(b[:, 0])[0], mae_high=interval(b[:, 0])[1],
                               bias_low=interval(b[:, 1])[0], bias_high=interval(b[:, 1])[1])
                rows.append(row)
    return rows


def random_label_placebo(raw, protocol):
    frame, held = training_inference_frame(raw)
    if len(frame) != protocol["expected_counts"]["train"]:
        raise ValueError("Training-only inference frame changed.")
    y = frame.A170.ge(7).to_numpy(float)
    w = (frame.analysis_weight * frame.wght_eq1000).to_numpy(float)
    blocks = list(frame.groupby("cntry_AN", sort=True).indices.values())
    rng = np.random.default_rng(protocol["inference_audit"]["seed"])
    gaps = []
    for _ in range(protocol["inference_audit"]["placebo_repetitions"]):
        assigned = np.zeros(len(frame), dtype=bool)
        for block in blocks:
            assigned[rng.permutation(block)[:len(block)//2]] = True
        def weighted(mask):
            return float(np.sum(y[mask] * w[mask]) / w[mask].sum())
        gaps.append(weighted(assigned) - weighted(~assigned))
    return {"n": len(frame), "countries": frame.cntry_AN.nunique(),
            "repetitions": len(gaps), "mean_gap": float(np.mean(gaps)),
            "interval": interval(gaps), "excluded_countries": held,
            "interpretation": "Training-only random-label design/software check, not a causal placebo or hidden-confounding bound."}


def make_register(protocol, primary, transfer, comparisons, subgroups, direction, cv_mae):
    boost = primary["boosting"]["mae"]["estimate"]
    eligible = [r for r in subgroups if r["model"] == "boosting" and r["eligible"]]
    worst_error = max(eligible, key=lambda r: r["mae"])
    worst_bias = max(eligible, key=lambda r: abs(r["mean_bias"]))
    skill = primary["boosting"]["skill"]["estimate"]
    degradation = boost / cv_mae - 1
    transfer_gap = transfer["boosting"]["mae"]["estimate"] / boost - 1
    records = [
        ("T01", skill, "green" if skill >= .20 else ("amber" if skill >= .05 else "red"), "relative baseline improvement"),
        ("T02", comparisons["forest"]["gain"], comparisons["forest"]["status"], "forest MAE minus boosting MAE"),
        ("T03", comparisons["ordinal"]["gain"], comparisons["ordinal"]["status"], "ordinal MAE minus boosting MAE"),
        ("T04", degradation, upper_status(degradation, .10, .20), "relative CV-to-test degradation"),
        ("T05", worst_error["mae"] - boost, upper_status(worst_error["mae"] - boost, .30, .50),
         f"worst eligible subgroup: {worst_error['field']}={worst_error['value']}"),
        ("T06", abs(worst_bias["mean_bias"]), upper_status(abs(worst_bias["mean_bias"]), .25, .50),
         f"worst eligible subgroup: {worst_bias['field']}={worst_bias['value']}"),
        ("T07", direction["wrong_way_fraction"], upper_status(direction["wrong_way_fraction"], .05, .15), "associational expected-score response"),
        ("T08", transfer_gap, upper_status(transfer_gap, .10, .20), "secondary country-transfer degradation"),
    ]
    specifications = {t["id"]: t for t in protocol["tests"]}
    return [{**specifications[t], "value": float(value), "status": status, "detail": detail}
            for t, value, status, detail in records]


def run(root):
    root = Path(root).resolve()
    protocol, models, identity = assets(root)
    receipt = seal(root, identity)
    local, output = root / "03_assure/local", root / "03_assure/results"
    state_path = local / "evaluation_state.json"
    if state_path.exists():
        state = json.loads(state_path.read_text())
        if state["identity"] != identity:
            raise ValueError("Sealed evaluation identity changed; no new test access allowed.")
        if state["status"] == "complete":
            for path, digest in state["aggregate_sha256"].items():
                if sha256(root / path) != digest:
                    raise ValueError(f"Saved aggregate was altered: {path}")
            print("Reusing the sealed Part I results; no new predictions or test analysis.")
            return json.loads((output / "backtest.json").read_text())
        raise ValueError("An incomplete evaluation exists. Investigate and document the failure; do not silently reopen it.")
    write_json(state_path, {"identity": identity, "status": "started", "started_at_utc": utc()})
    output.mkdir(parents=True, exist_ok=True)
    raw = load_source(root / protocol["source"]["path"])
    labels, held = split_respondents(raw, seed=protocol["split_seed"])
    counts = {str(k): int(v) for k, v in labels.value_counts().items()}
    if counts != protocol["expected_counts"] or held != protocol["held_out_countries"]:
        raise ValueError("Original split does not match the pre-test protocol.")
    if tuple(protocol["features"]) != CORE or protocol["target"] in CORE:
        raise ValueError("Predictor contract changed.")
    selection = json.loads((root / "02_develop/results/selection.json").read_text())
    cv = {r["model"]: r for r in selection["candidates"]}
    data, estimates, losses, boots, metric_rows = {}, {}, {}, {}, []
    subgroup_rows = []
    for index, partition in enumerate(("same_country_test", "country_test")):
        frame = raw.loc[labels.eq(partition)].reset_index(drop=True)
        print(f"Frozen evaluation: {partition}, n={len(frame):,}", flush=True)
        started = time.perf_counter()
        p = predictions(models, frame)
        np.savez_compressed(local / f"{partition}_predictions.npz", y=frame.A170.to_numpy(int),
                            uniqid=frame.uniqid.to_numpy(), country=frame.cntry_AN.to_numpy(str), **p)
        estimate, rows, columns, boot = partition_summary(frame, p, protocol, 42 + index)
        estimates[partition], losses[partition], boots[partition] = estimate, columns, boot
        data[partition] = frame
        metric_rows.extend({"partition": partition, **r} for r in rows)
        if partition == "same_country_test":
            subgroup_rows = subgroup_summary(frame, p, protocol, 1000)
        else:
            for name in NAMES:
                for country in sorted(frame.cntry_AN.unique()):
                    mask = frame.cntry_AN.eq(country).to_numpy()
                    col = columns[name]
                    b = stratified_means(col["mae"][mask], np.repeat(country, mask.sum()),
                                         protocol["bootstrap"]["subgroup_repetitions"], 5000 + len(metric_rows))
                    metric_rows.append({"partition": "country:" + country, "model": name, "metric": "mae",
                                        "estimate": float(col["mae"][mask].mean()),
                                        "low": interval(b[:, 0])[0], "high": interval(b[:, 0])[1], "n": int(mask.sum())})
        print(f"  Frozen predictions and intervals complete in {time.perf_counter()-started:.1f}s", flush=True)
    primary = estimates["same_country_test"]
    pb = boots["same_country_test"]
    comparisons = {}
    for name in ("forest", "ordinal"):
        index = NAMES.index(name)
        gain = primary[name]["mae"]["estimate"] - primary["boosting"]["mae"]["estimate"]
        draws = pb[:, 4*index] - pb[:, 12]
        comparisons[name] = {"gain": gain, "interval": interval(draws), "p_raw": centered_pvalue(gain, draws)}
    frame = data["same_country_test"]
    mz = mz_regression(frame.A170.to_numpy(int), losses["same_country_test"]["boosting"]["mean"], frame.cntry_AN.to_numpy(str))
    adjusted = holm([comparisons["forest"]["p_raw"], comparisons["ordinal"]["p_raw"], mz["p_raw"]])
    for index, name in enumerate(("forest", "ordinal")):
        c = comparisons[name]
        c["p_holm"] = adjusted[index]
        c["status"] = comparison_status(c["gain"], c["p_holm"], protocol["comparison"]["practical_mae_margin"])
    mz["p_holm"] = adjusted[2]
    eligible = frame.A173.between(1, 9)
    changed = frame.loc[eligible].copy()
    changed["A173"] += 1
    with threadpool_limits(limits=1):
        changed_mean = models["boosting"].predict_proba(clean_features(changed)) @ np.arange(1, 11)
    original_mean = losses["same_country_test"]["boosting"]["mean"][eligible.to_numpy()]
    delta = changed_mean - original_mean
    wrong = delta < -protocol["direction"]["wrong_way_mean_decrease"]
    b = stratified_means(wrong.astype(float), changed.cntry_AN.to_numpy(str), protocol["bootstrap"]["repetitions"], 7000)
    direction = {"n": len(changed), "wrong_way_fraction": float(wrong.mean()), "interval": interval(b[:, 0]),
                 "mean_score_change": float(delta.mean()), "median_score_change": float(np.median(delta)),
                 "p05_p95_change": np.quantile(delta, [.05, .95]).tolist(), "causal": False}
    training = raw.loc[labels.eq("train")].reset_index(drop=True)
    training_p = predictions(models, training)
    train_scores = {name: {metric: float(loss_columns(training.A170.to_numpy(int), training_p[name])[metric].mean())
                          for metric in METRICS} for name in NAMES}
    diagnostics = []
    for name in NAMES:
        col = losses["same_country_test"][name]
        for score in range(1, 11):
            mask = frame.A170.eq(score).to_numpy()
            diagnostics.append({"model": name, "actual_score": score, "n": int(mask.sum()),
                                "mae": float(col["mae"][mask].mean()),
                                "mean_median_residual": float(col["median_residual"][mask].mean()),
                                "large_error_fraction": float(np.mean(col["mae"][mask] >= 4))})
    register = make_register(protocol, primary, estimates["country_test"], comparisons, subgroup_rows, direction, cv["boosting"]["mae"])
    statuses = {r["id"]: r["status"] for r in register}
    if statuses["T01"] == "red":
        decision = "Back to Develop: inadequate improvement over the naive benchmark."
    elif any(statuses[t] == "red" for t in ("T02", "T03")):
        decision = "Review frozen challenger: incumbent is practically and statistically inferior; no automatic replacement."
    elif any(statuses[t] == "red" for t in ("T05", "T06")):
        decision = "Retain frozen champion for bounded research comparison; no unrestricted subgroup sign-off. Review flagged groups before wider use."
    else:
        decision = "Retain frozen champion for research in represented historical contexts, subject to all amber limitations."
    result = {"protocol": protocol, "receipt": receipt, "identity": identity, "counts": counts,
              "partitions": estimates, "training_scores": train_scores,
              "cv_scores": {name: {metric: cv[name][metric] for metric in METRICS} for name in NAMES},
              "production_validation": json.loads((root / "02_develop/results/production_validation.json").read_text()),
              "comparisons": comparisons, "mz": mz, "direction": direction,
              "register": register, "decision": decision,
              "inference_placebo": random_label_placebo(raw, protocol),
              "inference_reference": json.loads((root / "02_develop/results/inference.json").read_text()),
              "income_reference": json.loads((root / "02_develop/results/income_sensitivity.json").read_text()),
              "model_file_bytes": {name: (root / spec["path"]).stat().st_size for name, spec in protocol["models"].items()},
              "completed_at_utc": utc(), "fitting_calls": 0,
              "limitations": ["Approximate iid-within-country metric intervals; no definitive national PSU/strata identifiers.",
                              "Six transfer countries are too few for strong claims about arbitrary new contexts.",
                              "Numeric-mean bias/MZ is auxiliary; original ordinal-median MAE rule is unchanged.",
                              "Local protocol receipt is not independent third-party preregistration."]}
    pd.DataFrame(metric_rows).to_csv(output / "metrics.csv", index=False)
    pd.DataFrame(subgroup_rows).to_csv(output / "subgroups.csv", index=False)
    pd.DataFrame(diagnostics).to_csv(output / "errors_by_actual_score.csv", index=False)
    pd.DataFrame(register).to_csv(output / "test_register.csv", index=False)
    write_json(output / "backtest.json", result)
    aggregates = {str(p.relative_to(root)): sha256(p) for p in output.iterdir() if p.is_file()}
    write_json(state_path, {"identity": identity, "status": "complete", "completed_at_utc": utc(),
                            "aggregate_sha256": aggregates})
    print(decision, flush=True)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="Evaluate frozen candidates under the sealed Assure protocol.")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--seal-only", action="store_true", help="Record the protocol receipt without reading respondent labels.")
    args = parser.parse_args(argv)
    if args.seal_only:
        _, _, identity = assets(args.root)
        receipt = seal(args.root, identity)
        print("Protocol sealed before test access:", receipt["sealed_at_utc"])
        print("Protocol SHA-256:", identity["protocol_sha256"])
    else:
        run(args.root)


if __name__ == "__main__":
    main()
