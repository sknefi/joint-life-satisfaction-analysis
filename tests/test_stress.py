"""Synthetic tests: training isolation, unknown countries and data failures."""

import copy
import json
from pathlib import Path
import tempfile
import unittest

import joblib
import numpy as np
import pandas as pd

from evs_assure.protocol import runtime, sha256, write_json
from evs_assure.stress.analysis import run
from evs_assure.stress.diagnostics import (
    context_count, evaluate_profiles, load_training_predictors, training_support)
from evs_model.config import CORE
from evs_model.data import clean_features
from evs_model.models import SurveyEncoder


def plan():
    path = Path(__file__).resolve().parents[1]/"03_assure/protocol/part3_plan.json"
    return json.loads(path.read_text())


def synthetic_training():
    reference = plan()["reference_profile"]
    rows = [{**reference, "cntry_AN": country, "X028": job, "X047E_EVS5": income}
            for country in ("CZ", "DE") for job, income in ((1, 6), (7, 2), (1, 2), (7, 6))]
    return clean_features(pd.DataFrame(rows))


class FrozenPredictor:
    """No fit method: a stress evaluation must only call prediction."""
    def __init__(self, X):
        self.named_steps = {"encode": SurveyEncoder().fit(X)}

    def predict_proba(self, X):
        income = X.X047E_EVS5.fillna(4).to_numpy()
        high = np.clip(.4+.04*income-.1*X.X028.eq(7).to_numpy(), .1, .9)
        p = np.zeros((len(X), 10)); p[:, 2] = 1-high; p[:, 7] = high
        return p


def bundle(X):
    return {"schema_version": 1, "classes": list(range(1, 11)), "features": list(CORE),
            "countries": ["CZ", "DE"], "estimator": FrozenPredictor(X),
            "versions": runtime(), "training_rows": len(X)}


class StressTests(unittest.TestCase):
    def test_training_projection_excludes_holdout_and_target(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw = synthetic_training(); raw["uniqid"] = np.arange(len(raw)); raw["A170"] = 999
            bad = raw.iloc[[0]].copy(); bad["uniqid"] = 999; bad["X003"] = 999; bad["cntry_AN"] = "AT"
            pd.concat([raw, bad]).to_parquet(root/"source.parquet", index=False)
            manifest = pd.DataFrame({"uniqid": [*range(len(raw)), 999], "partition": ["train"]*len(raw)+["country_test"]})
            manifest.to_csv(root/"split.csv", index=False)
            X = load_training_predictors(root/"source.parquet", root/"split.csv", len(raw))
            self.assertEqual(tuple(X.columns), CORE)
            self.assertEqual(len(X), len(raw))
            self.assertEqual(set(X.cntry_AN), {"CZ", "DE"})
            self.assertNotIn("A170", X)
            with self.assertRaisesRegex(ValueError, "count"):
                load_training_predictors(root/"source.parquet", root/"split.csv", 99)
            manifest.loc[1, "uniqid"] = 0; manifest.to_csv(root/"split.csv", index=False)
            with self.assertRaisesRegex(ValueError, "unique"):
                load_training_predictors(root/"source.parquet", root/"split.csv", len(raw))

    def test_support_handles_missingness_and_top_coded_age(self):
        X = synthetic_training(); X.loc[0, "X003"] = 82; X.loc[1, "X003"] = np.nan
        support = {r["field"]: r for r in training_support(X)}
        self.assertEqual(support["X003"]["maximum"], 82)
        self.assertEqual(support["X003"]["missing_n"], 1)
        self.assertIn("82+", support["X003"]["note"])
        self.assertEqual(support["cntry_AN"]["categories"], ["CZ", "DE"])

    def test_scenario_changes_only_declared_fields(self):
        X = synthetic_training(); p = plan(); before = copy.deepcopy(p)
        _, inputs, _, _ = evaluate_profiles(bundle(X), X, p)
        cases = {r["case"]: r for r in inputs}; ref = cases["reference"]; stress = cases["economic_stress"]
        differences = {field for field in CORE if ref[field] != stress[field]}
        self.assertEqual(differences, {"X028", "X047E_EVS5"})
        self.assertEqual(stress["X028"], 7)
        self.assertEqual(p, before)

    def test_broken_inputs_follow_public_validation(self):
        X = synthetic_training()
        rows, _, checks, _ = evaluate_profiles(bundle(X), X, plan())
        statuses = {r["case"]: r["status"] for r in checks}
        self.assertEqual(statuses.pop("missing_income"), "accepted_missing")
        self.assertEqual(set(statuses.values()), {"rejected"})
        self.assertEqual(len(statuses), 6)
        for r in rows:
            self.assertAlmostEqual(sum(r[f"p_{i}"] for i in range(1, 11)), 1)
            self.assertLessEqual(r["range_lower"], r["median"])
            self.assertGreaterEqual(r["range_upper"], r["median"])

    def test_unseen_country_internal_diagnostic_stays_separate(self):
        X = synthetic_training()
        profiles, _, _, unknown = evaluate_profiles(bundle(X), X, plan())
        outside = next(r for r in profiles if r["case"] == "unseen_country")
        self.assertEqual(outside["public_status"], "rejected")
        self.assertEqual(outside["training_context_n"], 0)
        self.assertTrue(unknown["identical_encoded_profiles"])
        self.assertTrue(unknown["identical_predictions"])

    def test_context_count_is_coarse_overlap_not_full_profile(self):
        X = synthetic_training(); profile = plan()["reference_profile"]
        self.assertEqual(context_count(X, profile), 1)
        self.assertEqual(context_count(X, {**profile, "X003": 99}), 1)
        self.assertEqual(context_count(X, {**profile, "cntry_AN": "AT"}), 0)

    def test_end_to_end_reuse_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for relative in ("03_assure/protocol", "03_assure/results/part2", "02_develop/local", "models", "data/processed"):
                (root/relative).mkdir(parents=True, exist_ok=True)
            X = synthetic_training(); raw = X.copy(); raw["uniqid"] = np.arange(len(X)); raw["A170"] = 999
            raw.to_parquet(root/"data/processed/evs_v5_0.parquet", index=False)
            pd.DataFrame({"uniqid": raw.uniqid, "partition": "train"}).to_csv(root/"02_develop/local/split_manifest.csv", index=False)
            joblib.dump(bundle(X), root/"models/evs_v0_1_0.joblib")
            write_json(root/"03_assure/results/backtest.json", {"identity": {"versions": runtime()},
                "direction": {"wrong_way_fraction": .04, "n": 100, "interval": [.02, .06]}, "inference_reference": {}})
            write_json(root/"03_assure/results/part2/uncertainty.json", {"groups": {"same_country_test": {
                "span": {"estimate": 5.3}, "coverage": {"estimate": .96}}}})
            p = plan(); p["training_partition"]["n"] = len(X)
            paths = ["models/evs_v0_1_0.joblib", "data/processed/evs_v5_0.parquet", "02_develop/local/split_manifest.csv",
                     "03_assure/results/backtest.json", "03_assure/results/part2/uncertainty.json"]
            p["inputs"] = {name: sha256(root/name) for name in paths}
            path = root/"03_assure/protocol/part3_plan.json"; write_json(path, p)
            path.with_suffix(".sha256").write_text(sha256(path))
            first = run(root); self.assertEqual(first, run(root))
            self.assertEqual(first["training_n"], len(X))
            result = root/"03_assure/results/part3/profiles.csv"
            result.write_text(result.read_text()+"changed\n")
            with self.assertRaisesRegex(ValueError, "result changed"):
                run(root)
            source = root/"02_develop/local/split_manifest.csv"
            source.write_text(source.read_text()+"\n")
            with self.assertRaisesRegex(ValueError, "input changed"):
                run(root)


if __name__ == "__main__":
    unittest.main()
