"""Synthetic checks for Part II bins, ranges, paired resampling and sealed reuse."""

import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from evs_assure.protocol import runtime, sha256, write_json
from evs_assure.uncertainty.analysis import identity, run
from evs_assure.uncertainty.calibration import (
    analyse_group, bin_ids, prediction_ranges, reliability_rows, validate)


class CalibrationTests(unittest.TestCase):
    def test_bin_boundaries_and_empty_bins(self):
        edges = np.arange(11)/10
        self.assertEqual(bin_ids([0, .1, .9, 1], edges).tolist(), [0, 1, 9, 9])
        rows, ece = reliability_rows([0, 1], [.2, .8], edges)
        self.assertAlmostEqual(ece, .2)
        self.assertEqual(sum(r["n"] for r in rows), 2)
        self.assertIsNone(rows[0]["observed"])
        self.assertFalse(any(r["plotted"] for r in rows))

    def test_known_calibration_includes_sparse_bins(self):
        rows, ece = reliability_rows([0, 0, 1, 1], [.5]*4, [0, .5, 1])
        self.assertEqual(ece, 0)
        self.assertFalse(rows[1]["plotted"])
        _, ece = reliability_rows([1], [.1], [0, .5, 1])
        self.assertAlmostEqual(ece, .9)

    def test_invalid_inputs_are_rejected(self):
        p = np.full((2, 10), .1)
        for y in ([1.5, 2], [0, 11], [np.nan, 2], [[1, 2]]):
            with self.assertRaises(ValueError):
                validate(y, p)
        for bad in (p*2, -p, p[:, :9], np.full_like(p, np.nan)):
            with self.assertRaises(ValueError):
                validate([1, 2], bad)
        for edges in ([0, .8, .2, 1], [.1, 1], [0, .5, .5, 1]):
            with self.assertRaises(ValueError):
                bin_ids([.2], edges)

    def test_prediction_ranges_cover_answers_not_means(self):
        p = np.zeros((2, 10)); p[:, 4] = 1
        r = prediction_ranges([5, 6], p)
        self.assertEqual(r["lower"].tolist(), [5, 5])
        self.assertEqual(r["upper"].tolist(), [5, 5])
        self.assertEqual(r["covered"].tolist(), [1, 0])
        self.assertEqual(r["span"].tolist(), [0, 0])
        self.assertEqual(r["model_mass"].tolist(), [1, 1])
        p = np.full((10, 10), .1)
        r = prediction_ranges(np.arange(1, 11), p)
        self.assertTrue((r["model_mass"] >= .9-1e-12).all())
        self.assertEqual(r["lower"].tolist(), [1]*10)
        self.assertEqual(r["upper"].tolist(), [10]*10)
        self.assertTrue(r["covered"].all())

    def test_bootstrap_repeats_and_fixed_country_composition(self):
        y = np.array([1]*40+[10]*40)
        p = np.zeros((80, 10)); p[:40, 0] = 1; p[40:, 9] = 1
        countries = np.array(["A"]*40+["B"]*40)
        settings = dict(edges=np.arange(11)/10, repetitions=30, seed=42)
        a = analyse_group(y, p, countries, **settings)
        b = analyse_group(y, p, countries, **settings)
        self.assertEqual(a, b)
        self.assertEqual(a[0]["observed_high"]["interval"], [.5, .5])
        self.assertEqual(a[0]["coverage"]["interval"], [1, 1])
        self.assertEqual(a[0]["macro_class_ece"], 0)
        self.assertEqual(len(a[2]), 10)
        self.assertEqual(len(a[3]), 100)
        self.assertEqual(sum(r["n"] for r in a[1] if r["plotted"]), 80)

    def test_sparse_bins_remain_in_aggregate(self):
        y = np.array([1, 10])
        p = np.full((2, 10), .1)
        summary, bins, _, _ = analyse_group(y, p, ["A", "A"],
            edges=np.arange(11)/10, repetitions=10, seed=1)
        self.assertAlmostEqual(summary["ece"]["estimate"], .1)
        self.assertEqual(sum(r["n"] for r in bins), 2)
        self.assertTrue(all(r["observed_low"] is None for r in bins))


class SavedAnalysisTests(unittest.TestCase):
    def test_end_to_end_and_changed_inputs_or_results_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ("03_assure/protocol", "03_assure/local", "03_assure/results"):
                (root/name).mkdir(parents=True, exist_ok=True)
            y = np.array([1, 3, 5, 7, 9, 10])
            p = np.full((6, 10), .1)
            arrays = {"y": y, "uniqid": np.arange(6),
                      "country": np.array(["GE"]*3+["AL"]*3),
                      **{model: p for model in ("boosting", "forest", "ordinal", "baseline")}}
            for partition in ("same_country_test", "country_test"):
                np.savez(root/f"03_assure/local/{partition}_predictions.npz", **arrays)
            backtest = root/"03_assure/results/backtest.json"
            write_json(backtest, {"identity": {"versions": runtime()}, "inference_reference": {}})
            source = Path(__file__).resolve().parents[1]/"03_assure/protocol/part2_plan.json"
            plan = json.loads(source.read_text())
            plan["inputs"] = {str(f.relative_to(root)): sha256(f) for f in
                              [backtest, *(root/"03_assure/local").glob("*.npz")]}
            for spec in plan["partitions"].values():
                spec["n"] = 6
            plan["bootstrap"]["repetitions"] = 10
            path = root/"03_assure/protocol/part2_plan.json"
            write_json(path, plan); path.with_suffix(".sha256").write_text(sha256(path))
            first = run(root)
            self.assertEqual(first, run(root))
            self.assertEqual(first["groups"]["same_country_test"]["n"], 6)
            saved = root/"03_assure/results/part2/summary.csv"
            saved.write_text(saved.read_text()+"changed\n")
            with self.assertRaisesRegex(ValueError, "result changed"):
                run(root)
            backtest.write_text(backtest.read_text()+"\n")
            with self.assertRaisesRegex(ValueError, "input changed"):
                identity(root, root)


if __name__ == "__main__":
    unittest.main()
