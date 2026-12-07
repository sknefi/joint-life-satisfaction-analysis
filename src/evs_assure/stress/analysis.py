"""Separately reproducible Part III; original models and assurance artifacts are read-only."""

import hashlib
import json
from pathlib import Path

import pandas as pd

from evs_assure.protocol import runtime, sha256, write_json
from evs_model.cli import load_bundle
from .diagnostics import evaluate_profiles, load_training_predictors, training_support


OUTPUTS = ("stress.json", "training_support.csv", "reference_country_support.csv",
           "profiles.csv", "scenario_inputs.csv", "broken_inputs.csv")


def identity(root, inputs_root):
    root, inputs_root = Path(root), Path(inputs_root)
    path = root/"03_assure/protocol/part3_plan.json"
    if sha256(path) != path.with_suffix(".sha256").read_text().split()[0]:
        raise ValueError("Part III protocol checksum changed.")
    plan = json.loads(path.read_text())
    for relative, expected in plan["inputs"].items():
        if sha256(inputs_root/relative) != expected:
            raise ValueError(f"Frozen Part III input changed: {relative}")
    previous = json.loads((inputs_root/"03_assure/results/backtest.json").read_text())
    if runtime() != previous["identity"]["versions"]:
        raise ValueError("Use the original Python 3.12 assurance environment.")
    code = hashlib.sha256(b"".join(p.read_bytes() for p in sorted(Path(__file__).parent.glob("*.py")))).hexdigest()
    return plan, {"plan_sha256": sha256(path), "inputs": plan["inputs"],
                  "code_sha256": code, "versions": runtime()}


def run(root, inputs_root=None):
    root = Path(root); inputs_root = Path(inputs_root) if inputs_root else root
    plan, current = identity(root, inputs_root)
    output = root/"03_assure/results/part3"; manifest_path = output/"manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        if manifest["identity"] != current:
            raise ValueError("Part III identity changed; preserve the completed results.")
        for name, digest in manifest["outputs"].items():
            if sha256(output/name) != digest:
                raise ValueError(f"Part III result changed: {name}")
        print("Reused verified Part III aggregates; no model calls repeated.")
        return json.loads((output/"stress.json").read_text())
    if any((output/name).exists() for name in OUTPUTS):
        raise ValueError("Incomplete Part III output; inspect before reproducing in a fresh directory.")
    bundle = load_bundle(inputs_root/"models/evs_v0_1_0.joblib")
    if bundle["versions"] != runtime() or bundle["training_rows"] != plan["training_partition"]["n"]:
        raise ValueError("Champion environment or training count differs.")
    X = load_training_predictors(inputs_root/"data/processed/evs_v5_0.parquet",
                                 inputs_root/plan["training_partition"]["path"],
                                 plan["training_partition"]["n"])
    support = training_support(X)
    country = plan["reference_profile"]["cntry_AN"]
    local = training_support(X.loc[X.cntry_AN.eq(country)])
    profiles, input_rows, broken, unknown = evaluate_profiles(bundle, X, plan)
    previous = json.loads((inputs_root/"03_assure/results/backtest.json").read_text())
    uncertainty = json.loads((inputs_root/"03_assure/results/part2/uncertainty.json").read_text())
    case = {r["case"]: r for r in profiles}; ref = case["reference"]; stressed = case[plan["stress"]["name"]]
    delta = {"median": stressed["median"]-ref["median"],
             "expected_score": stressed["expected_score"]-ref["expected_score"],
             "probability_high_pp": 100*(stressed["probability_high"]-ref["probability_high"])}
    result = {"identity": current, "training_n": len(X), "training_countries": bundle["countries"],
              "reference_country_n": int(X.cntry_AN.eq(country).sum()), "training_support": support,
              "reference_country_support": local, "profiles": profiles,
              "scenario_inputs": input_rows, "scenario_delta": delta, "broken_inputs": broken,
              "unknown_country_encoding": unknown, "previous_evidence": {
                  "wrong_way_fraction": previous["direction"]["wrong_way_fraction"],
                  "wrong_way_n": previous["direction"]["n"],
                  "wrong_way_interval": previous["direction"]["interval"],
                  "primary_mean_range_span": uncertainty["groups"]["same_country_test"]["span"]["estimate"],
                  "primary_coverage": uncertainty["groups"]["same_country_test"]["coverage"]["estimate"],
                  "inference_reference": previous["inference_reference"]},
              "decision": plan["decision"], "interpretation": {
                  "scenario": plan["stress"]["description"], "outside_support": plan["outside_support"]["description"],
                  "context_n": "Country x employment x income training count; coarse overlap only, not full-profile support.",
                  "range": plan["probability_summary"]["range"],
                  "no_performance_test": "Invented cases have no true outcomes: no accuracy, coverage, effect estimate or causal validation is computed."}}
    output.mkdir(parents=True, exist_ok=True)
    write_json(output/"stress.json", result)
    for name, rows in (("training_support.csv", support), ("reference_country_support.csv", local)):
        pd.DataFrame([{**row, "categories": json.dumps(row["categories"])} for row in rows]).to_csv(output/name, index=False)
    for name, rows in (("profiles.csv", profiles), ("scenario_inputs.csv", input_rows), ("broken_inputs.csv", broken)):
        pd.DataFrame(rows).to_csv(output/name, index=False)
    write_json(manifest_path, {"identity": current, "outputs": {name: sha256(output/name) for name in OUTPUTS}})
    print("Created Part III training-support and synthetic-profile stress results; no fitting or holdout scoring.")
    return result
