#!/usr/bin/env python3
"""Verify sealed predictions and complete planned country-level intervals.

Reads private saved predictions, never the source survey. Adds descriptive
candidate-country intervals under the already frozen resampling specification;
does not change any selection, threshold, model, or existing evaluated result.
"""

from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np
import pandas as pd

from evs_model.metrics import scores
from evs_assure.protocol import sha256, write_json
from evs_assure.statistics import interval, loss_columns, stratified_means

ROOT=Path(__file__).resolve().parents[1]


def main():
    result=json.loads((ROOT/'03_assure/results/backtest.json').read_text())
    plan=json.loads((ROOT/'03_assure/protocol/part1_plan.json').read_text())
    assert sha256(ROOT/'03_assure/protocol/part1_plan.json')==result['identity']['protocol_sha256']
    for spec in plan['models'].values():assert sha256(ROOT/spec['path'])==spec['sha256']
    metrics=pd.read_csv(ROOT/'03_assure/results/metrics.csv')
    subgroups=pd.read_csv(ROOT/'03_assure/results/subgroups.csv')
    identifiers=[];rows=[];max_difference=0.
    for partition in ['same_country_test','country_test']:
        path=ROOT/f'03_assure/local/{partition}_predictions.npz'
        with np.load(path,allow_pickle=False) as archive:
            y,countries,ids=archive['y'],archive['country'],archive['uniqid']
            assert len(y)==plan['expected_counts'][partition]
            assert len(np.unique(ids))==len(ids)
            identifiers.append(ids)
            assert (set(countries)==set(plan['held_out_countries']))==(partition=='country_test')
            for index,name in enumerate(['baseline','ordinal','forest','boosting']):
                p=archive[name]
                observed=scores(y,p)
                for metric,value in observed.items():
                    expected=result['partitions'][partition][name][metric]['estimate']
                    max_difference=max(max_difference,abs(value-expected))
                    assert abs(value-expected)<1e-12,(partition,name,metric)
                if partition!='same_country_test':continue
                columns=loss_columns(y,p)
                for country_index,country in enumerate(sorted(set(countries))):
                    mask=countries==country
                    boot=stratified_means(columns['mae'][mask],countries[mask],
                        plan['bootstrap']['subgroup_repetitions'],1000+country_index*4+index)
                    row={'partition':partition,'country':country,'model':name,'n':int(mask.sum()),
                         'mae':float(columns['mae'][mask].mean()),'low':interval(boot[:,0])[0],
                         'high':interval(boot[:,0])[1]}
                    if name=='boosting':
                        original=subgroups[(subgroups.field=='country')&(subgroups.value==country)&(subgroups.model==name)].iloc[0]
                        np.testing.assert_allclose([row['mae'],row['low'],row['high']],
                            [original.mae,original.mae_low,original.mae_high],atol=1e-12)
                    rows.append(row)
    assert not np.intersect1d(*identifiers).size
    pd.DataFrame(rows).to_csv(ROOT/'03_assure/results/candidate_country_intervals.csv',index=False)
    hashes={str(p.relative_to(ROOT)):sha256(p) for p in (ROOT/'03_assure/results').iterdir()
            if p.is_file() and p.name!='verification.json'}
    write_json(ROOT/'03_assure/results/verification.json',{
        'verified_at_utc':datetime.now(timezone.utc).isoformat(),'primary_cases':len(identifiers[0]),
        'transfer_cases':len(identifiers[1]),'test_sets_disjoint':True,
        'probability_and_metric_parity_max_difference':max_difference,
        'candidate_country_interval_rows':len(rows),'aggregate_sha256':hashes,
        'postprocessing':'Planned descriptive country intervals completed from sealed predictions; no source-survey access, new hypotheses, model fitting or decision changes.'})
    print('Verified sealed cases, probabilities, all four metrics and disjoint tests.')
    print('Maximum difference versus independent Develop metrics:',max_difference)
    print('Candidate-country interval rows:',len(rows))


if __name__=='__main__':main()
