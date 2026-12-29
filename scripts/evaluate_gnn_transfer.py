"""Fixed GNN transfer to the broader supplier panel at six reviewed disruptions."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from compare_disruptions import event_rows
from train_directed_gnn import graph
from src.graph_learning import fit_graphs
from src.model_validation import check_temporal_split,event_comparison,shifted_event_date


def evaluate(anchor_offset=0):
    torch.set_num_threads(1)
    protocol=json.loads((ROOT/'checks/gnn-transfer-protocol.json').read_text(encoding='utf-8'))
    train_panel=pd.read_csv(ROOT/'documentation/customer-share-predictions.csv')
    sample=pd.read_csv(ROOT/'documentation/product-match-results.csv')
    cases=[(date,g.event.iloc[0],set(g.symbol))for date,g in sample.groupby('date')]
    original_dates={name:day for day,name,_ in cases}
    if anchor_offset:
        sessions=pd.read_csv(ROOT/'data/study_prices.csv',usecols=['Date','NIFTY_AUTO']).dropna().Date
        cases=[(shifted_event_date(day,sessions,anchor_offset),name,links)for day,name,links in cases]
    external=event_rows(cases,('FIEMIND',))
    kind=sample.set_index('event').kind.to_dict()
    external['kind']=external.event.map(kind)
    if anchor_offset:external['original_anchor']=external.event.map(original_dates)
    rows=[]
    splits=[]
    for date,test in external.groupby('date',sort=True):
        train=train_panel[train_panel.end < date].copy()
        check_temporal_split(train,test)
        scaler=StandardScaler().fit(train[['relative_return','volatility']])
        out=test.copy()
        out['historical_rate']=float(train.outcome.mean())
        splits.append({'test_date':date,'test_rows':len(test),'training_rows':len(train),
            'training_events':int(train.event.nunique()),'latest_training_outcome_end':train.end.max()})
        for name,edges in [('no_edges',False),('directed_gnn',True)]:
            graphs=[graph(g,scaler,edges)for _,g in train.groupby(['date','event'])]
            predictions=[]
            for seed in protocol['seeds']:
                model=fit_graphs(graphs,seed=seed,epochs=protocol['epochs'])
                x,adjacency,_=graph(test,scaler,edges)
                with torch.no_grad():predictions.append(torch.sigmoid(model(x,adjacency)[1:]).numpy())
            out[name]=np.mean(predictions,axis=0)
        for name,edges in [('price_logit',False),('link_logit',True)]:
            def features(frame):
                result=frame[['relative_return','volatility']].copy()
                result['production']=(~frame.event.str.contains('recall|service',case=False)).astype(float)
                if edges:result['linked']=frame.linked
                return result
            fit=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000))
            fit.fit(features(train),train.outcome)
            out[name]=fit.predict_proba(features(test))[:,1]
        rows.append(out)
    rows=pd.concat(rows,ignore_index=True)
    # The eight previously reviewed supplier outcomes must not silently change.
    if not anchor_offset:
        reviewed=sample.merge(rows,on=['date','event','symbol'],suffixes=('_saved','_fresh'),validate='one_to_one')
        if len(reviewed)!=len(sample) or not reviewed.outcome_saved.equals(reviewed.outcome_fresh):
            raise ValueError('Previously reviewed outcome labels changed')
    names=['historical_rate','price_logit','link_logit','no_edges','directed_gnn']
    report=event_comparison(rows,names)
    report.update({'protocol':protocol,'splits':splits,
        'broader_supplier_rows':len(rows),'previously_reviewed_supplier_rows':len(sample),
        'previously_reviewed_outcomes_preserved':True if not anchor_offset else None,
        'anchor_offset_sessions':anchor_offset,
        'inputs_sha256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in
            ['checks/gnn-transfer-protocol.json','data/study_prices.csv','data/extended_prices.csv','data/expanded.csv','documentation/customer-share-predictions.csv','documentation/product-match-results.csv']},
        'limits':'These six event dates were already reviewed in earlier analyses. Broader supplier labels are recomputed from saved prices, not new prospective evidence. Links are retrospective recorded customer relationships, not confirmed makers of every recalled part. No tuning or model promotion based on these results.'})
    prefix='gnn-transfer' if not anchor_offset else f'gnn-transfer-delay{anchor_offset}'
    rows.to_csv(ROOT/f'documentation/{prefix}-predictions.csv',index=False)
    (ROOT/f'documentation/{prefix}-evaluation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({key:report[key]for key in ['rows','events','event_weighted_brier','by_kind_event_weighted_brier','paired_comparisons']},indent=2))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--anchor-offset',type=int,choices=[0,1],default=0)
    args=parser.parse_args()
    evaluate(args.anchor_offset)
