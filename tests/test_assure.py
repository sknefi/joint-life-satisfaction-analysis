"""Synthetic-only checks of assurance calculations and the sealed-run guard."""

from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import joblib
import numpy as np
import pandas as pd

from evs_model.data import clean_features, split_respondents
from evs_model.metrics import scores
from evs_model.models import make_model
from evs_assure.backtesting import METRICS, run
from evs_assure.protocol import runtime, seal, sha256, write_json
from evs_assure.statistics import (centered_pvalue, comparison_status, holm,
                                  loss_columns, mz_regression, stratified_means, upper_status)
from test_modelling import synthetic_frame


class AssuranceTests(unittest.TestCase):
    def test_loss_vectors_match_develop_metrics(self):
        rng = np.random.default_rng(42)
        p = rng.dirichlet(np.ones(10), 100)
        y = rng.integers(1, 11, 100)
        loss = loss_columns(y, p)
        expected = scores(y, p)
        for key in METRICS:
            self.assertAlmostEqual(float(loss[key].mean()), expected[key], places=12)
        with self.assertRaises(ValueError):
            loss_columns(y, p * .9)

    def test_bootstrap_is_paired_stratified_and_repeatable(self):
        values = np.column_stack((np.r_[np.ones(3), np.full(7, 9.)], np.r_[np.ones(3), np.full(7, 9.)] + 2))
        labels = np.array(['A'] * 3 + ['B'] * 7)
        boot = stratified_means(values, labels, 100, 42)
        np.testing.assert_allclose(boot[:, 0], 6.6)
        np.testing.assert_allclose(boot[:, 1] - boot[:, 0], 2.)
        np.testing.assert_array_equal(boot, stratified_means(values, labels, 100, 42))

    def test_centered_test_and_holm_family(self):
        self.assertEqual(centered_pvalue(0., np.zeros(100)), 1.)
        self.assertLess(centered_pvalue(2., np.full(100, 2.)), .02)
        np.testing.assert_allclose(holm([.01, .04, .03]), [.03, .06, .06])

    def test_mz_detects_numeric_miscalibration(self):
        rng = np.random.default_rng(4)
        mean = rng.uniform(2, 8, 4000)
        y = 2 + .7 * mean + rng.normal(0, .1, len(mean))
        result = mz_regression(y, mean, np.resize(np.arange(20), len(y)))
        self.assertAlmostEqual(result['intercept'], 2., delta=.03)
        self.assertAlmostEqual(result['slope'], .7, delta=.01)
        self.assertLess(result['p_raw'], .001)
        self.assertTrue(np.isfinite(result['covariance']).all())
        with self.assertRaises(ValueError):
            mz_regression(y, np.ones(len(y)), np.arange(len(y)))

    def test_gate_boundaries_and_small_gain(self):
        self.assertEqual(upper_status(.1, .1, .2), 'green')
        self.assertEqual(upper_status(.2, .1, .2), 'amber')
        self.assertEqual(upper_status(.20001, .1, .2), 'red')
        self.assertEqual(comparison_status(.03, .001), 'amber')
        self.assertEqual(comparison_status(.05, .01), 'green')
        self.assertEqual(comparison_status(-.05, .01), 'red')
        self.assertEqual(comparison_status(.2, .2), 'amber')

    def test_receipt_is_not_silently_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            first = seal(d, {'version': 1})
            self.assertEqual(seal(d, {'version': 1}), first)
            with self.assertRaises(ValueError):
                seal(d, {'version': 2})

    def test_synthetic_end_to_end_and_saved_result_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name in ['03_assure/protocol', '03_assure/frozen', 'models',
                         'data/processed', '02_develop/results', 'src/evs_assure']:
                (root/name).mkdir(parents=True)
            original = Path(__file__).resolve().parents[1]
            plan = deepcopy(json.loads((original/'03_assure/protocol/part1_plan.json').read_text()))
            frame = synthetic_frame(2400)
            rng = np.random.default_rng(42)
            frame['cntry_AN'] = rng.choice(['CZ','SK','AT','DE','FR','PL','ES','IT','AL','AM','BG','CH'],len(frame))
            frame = frame.assign(study=1, gwght=1., wght_eq1000=1., pwght=1.)
            labels, held = split_respondents(frame)
            training = frame.loc[labels.eq('train')]
            baseline = make_model('baseline').fit(clean_features(training), training.A170)
            ordinal = make_model('ordinal', {'alpha':10}).fit(clean_features(training), training.A170)
            for name in ['baseline','ordinal','forest']:
                model = baseline if name=='baseline' else ordinal
                joblib.dump(model,root/plan['models'][name]['path'])
            joblib.dump({'estimator':ordinal,'versions':runtime()},root/'models/evs_v0_1_0.joblib')
            frame.to_parquet(root/'data/processed/evs_v5_0.parquet',index=False)
            plan['source']['sha256'] = sha256(root/plan['source']['path'])
            plan['expected_counts'] = {str(k):int(v) for k,v in labels.value_counts().items()}
            plan['held_out_countries'] = held
            plan['bootstrap'].update(repetitions=20,subgroup_repetitions=10)
            plan['inference_audit']['placebo_repetitions'] = 10
            for name in plan['models']:
                plan['models'][name]['sha256'] = sha256(root/plan['models'][name]['path'])
            references = {
                'selection.json':{'candidates':[{'model':name, **{k:2. for k in METRICS}} for name in ['baseline','ordinal','forest','boosting']]},
                'production_validation.json':{},'inference.json':{},'income_sensitivity.json':{},'splits.json':{}}
            for name, value in references.items():
                p = root/'02_develop/results'/name
                write_json(p,value)
                plan['reference_files'][str(p.relative_to(root))] = sha256(p)
            p = root/'03_assure/protocol/part1_plan.json'
            write_json(p,plan)
            p.with_suffix('.sha256').write_text(sha256(p)+'  part1_plan.json\n')
            with redirect_stdout(StringIO()):
                result = run(root)
            self.assertEqual(result['fitting_calls'],0)
            self.assertEqual(len(result['register']),8)
            self.assertEqual(result['counts'],plan['expected_counts'])
            with patch('evs_assure.backtesting.predictions',side_effect=AssertionError('Should reuse saved results')):
                with redirect_stdout(StringIO()):
                    reused = run(root)
            self.assertEqual(result['completed_at_utc'],reused['completed_at_utc'])
            (root/'03_assure/frozen/forest.joblib').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                run(root)


if __name__ == '__main__':
    unittest.main()
