"""Reproducible, separately sealed Part II aggregates. No estimators are loaded."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from evs_assure.protocol import runtime, sha256, write_json
from evs_assure.statistics import loss_columns
from .calibration import analyse_group, validate


OUTPUTS = ("uncertainty.json", "summary.csv", "calibration_bins.csv",
           "class_calibration.csv", "class_bins.csv", "model_disagreement.csv")


def identity(root, inputs_root):
    root, inputs_root = Path(root), Path(inputs_root)
    path = root / "03_assure/protocol/part2_plan.json"
    expected = path.with_suffix(".sha256").read_text().split()[0]
    if sha256(path) != expected:
        raise ValueError("Part II protocol checksum changed.")
    plan = json.loads(path.read_text())
    for relative, expected in plan["inputs"].items():
        if sha256(inputs_root / relative) != expected:
            raise ValueError(f"Part I input changed: {relative}")
    backtest = json.loads((inputs_root / "03_assure/results/backtest.json").read_text())
    if runtime() != backtest["identity"]["versions"]:
        raise ValueError("Use the exact original assurance environment.")
    code = hashlib.sha256(b"".join(p.read_bytes() for p in sorted(Path(__file__).parent.glob("*.py")))).hexdigest()
    return plan, {"plan_sha256": sha256(path), "inputs": plan["inputs"],
                  "code_sha256": code, "versions": runtime()}


def run(root, inputs_root=None):
    root = Path(root)
    inputs_root = Path(inputs_root) if inputs_root else root
    plan, current = identity(root, inputs_root)
    output = root / "03_assure/results/part2"
    manifest_path = output / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        if manifest["identity"] != current:
            raise ValueError("Part II identity changed; preserve the completed results.")
        for name, expected in manifest["outputs"].items():
            if sha256(output/name) != expected:
                raise ValueError(f"Part II result changed: {name}")
        print("Reused verified Part II aggregates; no predictions or models recomputed.")
        return json.loads((output / "uncertainty.json").read_text())
    if any((output/name).exists() for name in OUTPUTS):
        raise ValueError("Incomplete Part II output; inspect before reproducing in a fresh directory.")
    groups, all_bins, all_classes, all_class_bins, disagreement = {}, [], [], [], []
    def evaluate(label, y, p, country, seed):
        summary, bins, classes, class_bins = analyse_group(
            y, p, country, edges=plan["calibration"]["bin_edges"],
            repetitions=plan["bootstrap"]["repetitions"], seed=seed,
            minimum_n=plan["calibration"]["minimum_chart_bin_n"])
        groups[label] = summary
        all_bins.extend({"group": label, **r} for r in bins)
        all_classes.extend({"group": label, **r} for r in classes)
        all_class_bins.extend({"group": label, **r} for r in class_bins)
    for partition, spec in plan["partitions"].items():
        with np.load(inputs_root/f"03_assure/local/{partition}_predictions.npz", allow_pickle=False) as data:
            y, p = validate(data["y"], data[plan["champion"]])
            country = data["country"]
            if len(y) != spec["n"] or country.shape != y.shape or len(np.unique(data["uniqid"])) != len(y):
                raise ValueError(f"Wrong saved cases for {partition}.")
            evaluate(partition, y, p, country, spec["seed"])
            if partition == "same_country_test":
                median = loss_columns(y, p)["median"]
                for candidate in ("forest", "ordinal"):
                    validate(y, data[candidate])
                    other = loss_columns(y, data[candidate])["median"]
                    disagreement.append({"model": candidate, "n": len(y),
                                         "mean_absolute_median_difference": float(np.abs(median-other).mean()),
                                         "different_fraction": float((median != other).mean())})
                for label, item in plan["follow_up"].items():
                    take = country == label
                    if not take.any():
                        raise ValueError(f"Missing planned group {label}.")
                    evaluate(label, y[take], p[take], country[take], item["seed"])
    backtest = json.loads((inputs_root/"03_assure/results/backtest.json").read_text())
    result = {"identity": current, "groups": groups, "disagreement": disagreement,
              "inference_reference": backtest["inference_reference"],
              "interpretation": {"intervals": plan["bootstrap"]["limitation"],
                                 "prediction_range": plan["prediction_range"]["meaning"],
                                 "follow_up": "Georgia and Albania selected after Part I; exploratory.",
                                 "no_new_holdout": plan["scope"]}}
    output.mkdir(parents=True, exist_ok=True)
    write_json(output/"uncertainty.json", result)
    rows = []
    for label, group in groups.items():
        row = {"group": label, "n": group["n"], "countries": group["countries"],
               "macro_class_ece": group["macro_class_ece"]}
        for metric, item in group.items():
            if isinstance(item, dict):
                row.update({metric: item["estimate"], metric+"_low": item["interval"][0],
                            metric+"_high": item["interval"][1]})
        rows.append(row)
    for filename, rows in (("summary.csv", rows), ("calibration_bins.csv", all_bins),
                           ("class_calibration.csv", all_classes), ("class_bins.csv", all_class_bins),
                           ("model_disagreement.csv", disagreement)):
        pd.DataFrame(rows).to_csv(output/filename, index=False)
    write_json(manifest_path, {"identity": current, "outputs": {name: sha256(output/name) for name in OUTPUTS}})
    print("Created Part II aggregates from saved Part I probabilities only.")
    return result
