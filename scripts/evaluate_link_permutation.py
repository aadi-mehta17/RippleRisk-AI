"""Within-event customer-link negative controls; no deployed-model changes."""
from pathlib import Path
import hashlib
import json
import sys
import warnings
from importlib.metadata import version
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.evaluate_supplier_holdout import features
from src.model_validation import check_temporal_split


def evaluate():
    target=ROOT/'documentation/link-permutation-first-pass.json'
    if target.exists():raise FileExistsError('Preserve the frozen first pass')
    protocol=json.loads((ROOT/'checks/link-permutation-protocol.json').read_text())
    train=pd.read_csv(ROOT/'documentation/customer-share-predictions.csv')
    test=pd.read_csv(ROOT/'documentation/gnn-transfer-predictions.csv')
    rng=np.random.default_rng(protocol['seed'])
    actual=[];null=[];split=[]
    for date,group in test.groupby('date',sort=True):
        earlier=train[train.end.lt(date)]
        check_temporal_split(earlier,group)
        model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000))
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',message="'C' was deprecated.*",category=FutureWarning)
            model.fit(features(earlier,True),earlier.outcome)
        predictions=model.predict_proba(features(group,True))[:,1]
        drift=float(np.max(np.abs(predictions-group.link_logit.to_numpy())))
        if drift>1e-8:raise ValueError('Saved model probabilities were not reproduced')
        event=group.event.iloc[0];kind=group.kind.iloc[0]
        actual.append({'event':event,'kind':kind,'actual_link_brier':float(np.mean((predictions-group.outcome)**2)),
                       'historical_rate_brier':float(np.mean((group.historical_rate-group.outcome)**2)),
                       'recorded_links':int(group.linked.sum()),'supplier_rows':len(group)})
        split.append({'date':date,'latest_training_outcome_end':earlier.end.max(),'saved_probability_max_drift':drift})
        for draw in range(protocol['permutations']):
            shuffled=group.copy();shuffled['linked']=rng.permutation(group.linked.to_numpy())
            assert shuffled.linked.sum()==group.linked.sum()
            scores=model.predict_proba(features(shuffled,True))[:,1]
            null.append({'draw':draw,'event':event,'kind':kind,'brier':float(np.mean((scores-group.outcome)**2))})
    observed=pd.DataFrame(actual);controls=pd.DataFrame(null);summary={}
    for kind in ['all',*sorted(observed.kind.unique())]:
        a=observed if kind=='all'else observed[observed.kind.eq(kind)]
        n=controls if kind=='all'else controls[controls.kind.eq(kind)]
        distribution=n.groupby('draw').brier.mean();score=float(a.actual_link_brier.mean())
        summary[kind]={'events':len(a),'actual_link_brier':score,'historical_rate_brier':float(a.historical_rate_brier.mean()),
                       'shuffled_link_mean_brier':float(distribution.mean()),'shuffled_link_95_range':np.quantile(distribution,[.025,.975]).tolist(),
                       'lower_tail_rank_diagnostic':float((1+(distribution<=score).sum())/(len(distribution)+1))}
    result={'protocol':protocol,'summary':summary,'events':actual,'split_audit':split,
            'inputs_sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()for p in ['checks/link-permutation-protocol.json','documentation/customer-share-predictions.csv','documentation/gnn-transfer-predictions.csv']},
            'package_versions':{p:version(p)for p in ['numpy','pandas','scikit-learn']},'active_or_frozen_model_changed':False}
    controls.to_csv(ROOT/'documentation/link-permutation-controls.csv',index=False)
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':evaluate()
