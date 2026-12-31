"""Fixed outcome-definition sensitivity; no active-model or label-file writes."""
from pathlib import Path
import hashlib
import json
import sys
import warnings
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from importlib.metadata import version

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.evaluate_supplier_holdout import features
from src.model_validation import check_temporal_split,event_comparison


def evaluate():
    target=ROOT/'documentation/label-threshold-first-pass.json'
    if target.exists():raise FileExistsError('Preserve frozen first-pass results')
    protocol=json.loads((ROOT/'checks/label-threshold-protocol.json').read_text())
    original_train=pd.read_csv(ROOT/'documentation/customer-share-predictions.csv')
    original_test=pd.read_csv(ROOT/'documentation/gnn-transfer-predictions.csv')
    outputs=[];reports={};skipped=[];canonical_drift=0.0
    for cutoff in protocol['cutoffs']:
        train=original_train.copy();test=original_test.copy()
        train['outcome']=(train.excess < -cutoff).astype(int)
        test['outcome']=(test.excess < -cutoff).astype(int)
        if cutoff==.05:
            assert train.outcome.equals(original_train.outcome) and test.outcome.equals(original_test.outcome)
        fitted=[]
        for day,group in test.groupby('date',sort=True):
            earlier=train[train.end.lt(day)]
            out=group.copy();out['historical_rate']=float(earlier.outcome.mean())
            if earlier.outcome.nunique()!=2:
                skipped.append({'cutoff':cutoff,'date':day,'reason':'one training outcome class; no logistic probabilities'})
                continue
            check_temporal_split(earlier,group)
            for name,linked in [('price_logit',False),('link_logit',True)]:
                model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000))
                with warnings.catch_warnings():
                    warnings.filterwarnings('ignore',message="'C' was deprecated.*",category=FutureWarning)
                    model.fit(features(earlier,linked),earlier.outcome)
                out[name]=model.predict_proba(features(group,linked))[:,1]
                if cutoff==.05:
                    canonical_drift=max(canonical_drift,float(np.max(np.abs(out[name]-group[name]))))
            fitted.append(out)
        if len(fitted)>=2:
            rows=pd.concat(fitted,ignore_index=True)
            reports[str(cutoff)]=event_comparison(rows,['historical_rate','price_logit','link_logit'])
            outputs.append(rows.assign(target_cutoff=cutoff))
    if canonical_drift>1e-8:raise ValueError('Canonical frozen probabilities changed')
    result={'protocol':protocol,'targets':reports,'skipped_splits':skipped,
            'canonical_probability_max_drift':canonical_drift,'active_or_frozen_model_changed':False,
            'inputs_sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()for p in ['checks/label-threshold-protocol.json','documentation/customer-share-predictions.csv','documentation/gnn-transfer-predictions.csv']},
            'package_versions':{p:version(p)for p in ['numpy','pandas','scikit-learn']}}
    pd.concat(outputs,ignore_index=True).to_csv(ROOT/'documentation/label-threshold-predictions.csv',index=False)
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:{'rows':v['rows'],'events':v['events'],'brier':v['event_weighted_brier'],'by_kind':v['by_kind_event_weighted_brier']}for k,v in reports.items()},indent=2))


if __name__=='__main__':evaluate()
