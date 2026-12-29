"""Event-level diagnostics; no model selection on the reviewed test panel."""
import json
import itertools
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]

def main():
    data=pd.read_csv(ROOT/'documentation/directed-gnn-predictions.csv')
    data['kind']=np.where(data.event.str.contains('recall|service',case=False),'recall','production')
    names=['historical_rate','no_edges','directed_gnn','guarded_graph']
    for name in names:data[name+'_error']=(data[name]-data.outcome)**2
    events=[]
    for event,g in data.groupby('event'):
        events.append({'event':event,'kind':g.kind.iloc[0],'rows':len(g),'prevalence':float(g.outcome.mean()),
            **{n:float(g[n+'_error'].mean()) for n in names}})
    grouped={k:{n:float(g[n+'_error'].mean()) for n in names} for k,g in data.groupby('kind')}
    calibration={}
    for name in names:
        bins=[]
        for i in range(5):
            g=data[(data[name]>=i/5)&((data[name]<(i+1)/5) if i<4 else (data[name]<=1))]
            if len(g):bins.append({'lower':i/5,'rows':len(g),'mean_prediction':float(g[name].mean()),'observed_rate':float(g.outcome.mean())})
        calibration[name]=bins
    delta=np.array([e['guarded_graph']-e['historical_rate'] for e in events])
    resamples=np.array([np.mean(delta[list(sample)]) for sample in itertools.product(range(len(delta)),repeat=len(delta))])
    result={'events':events,'by_kind_brier':grouped,'calibration':calibration,
            'guard_minus_historical_brier':float(delta.mean()),'event_resampling_95':np.quantile(resamples,[.025,.975]).tolist(),
            'interpretation':'Positive Brier difference favors the historical-rate comparator. Only four event clusters: interval is exploratory, not strong statistical evidence. No test-set tuning or model promotion.'}
    (ROOT/'documentation/gnn-error-analysis.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='calibration'},indent=2))
if __name__=='__main__':main()
