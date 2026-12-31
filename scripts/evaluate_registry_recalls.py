"""Frozen manufacturer-registry transfer, separate from active predictions."""
from pathlib import Path
import hashlib,json,sys,warnings
from importlib.metadata import version
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.compare_disruptions import event_rows
from scripts.evaluate_supplier_holdout import features
from src.model_validation import check_temporal_split,event_comparison,shifted_event_date


def evaluate():
    target=ROOT/'documentation/registry-recall-first-pass.json'
    if target.exists():raise FileExistsError('Preserve the frozen first pass')
    protocol_path=ROOT/'checks/registry-recall-protocol.json'
    protocol=json.loads(protocol_path.read_text(encoding='utf-8'))
    train=pd.read_csv(ROOT/'documentation/customer-share-predictions.csv')
    sessions=pd.read_csv(ROOT/'data/study_prices.csv',usecols=['Date']).Date.tolist()
    outputs=[];reports={};split_audit=[]
    for delay in [0,1]:
        specs=[(shifted_event_date(row['date'],sessions,delay),row['name'],set())for row in protocol['events']]
        test=event_rows(specs,extra_symbols=('FIEMIND',)).drop(columns='linked')
        test['kind']='recall'
        for day,group in test.groupby('date'):
            earlier=train[train.end.lt(day)]
            check_temporal_split(earlier,group)
            if earlier.outcome.nunique()!=2:raise ValueError('Two training outcome classes required; do not invent model scores')
            model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000))
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore',message="'C' was deprecated.*",category=FutureWarning)
                model.fit(features(earlier,False),earlier.outcome)
            test.loc[group.index,'historical_rate']=float(earlier.outcome.mean())
            test.loc[group.index,'price_logit']=model.predict_proba(features(group,False))[:,1]
            split_audit.append({'delay':delay,'date':day,'training_rows':len(earlier),'latest_training_end':earlier.end.max(),'test_rows':len(group)})
        windows=test.groupby('date').end.max().sort_index()
        if any(windows.iloc[i]>=windows.index[i+1]for i in range(len(windows)-1)):raise ValueError('Selected test windows overlap')
        reports[str(delay)]=event_comparison(test,['historical_rate','price_logit'])
        reports[str(delay)]['windows']=windows.to_dict()
        outputs.append(test.assign(delay_sessions=delay))
    files=['checks/registry-recall-protocol.json','documentation/customer-share-predictions.csv','data/study_prices.csv','data/extended_prices.csv','data/expanded.csv']
    result={'protocol':protocol,'alignments':reports,'split_audit':split_audit,'active_or_frozen_model_changed':False,
            'inputs_sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()for p in files},
            'package_versions':{p:version(p)for p in ['numpy','pandas','scikit-learn']}}
    pd.concat(outputs,ignore_index=True).to_csv(ROOT/'documentation/registry-recall-predictions.csv',index=False)
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({key:{'rows':r['rows'],'events':r['events'],'brier':r['event_weighted_brier']}for key,r in reports.items()},indent=2))


if __name__=='__main__':evaluate()
