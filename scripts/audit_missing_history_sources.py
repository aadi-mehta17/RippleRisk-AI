"""Aggregate an optional cached quote diagnostic without publishing quote values."""
from pathlib import Path
import argparse,json,sys
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def reconcile(directory, audit):
    missing=directory[directory.Active.astype(str).eq('True') & directory.Type.isin(['Company security','Alternate equity']) & directory.PriceDays.astype(str).eq('0')]
    required={'venue','isin','status'}
    if not required.issubset(audit.columns):raise ValueError('Audit identifier/status columns required')
    bse=audit[audit.venue.eq('BSE')][['isin','status']]
    if bse['isin'].duplicated().any():raise ValueError('Duplicate BSE audit identifiers need review')
    rows=missing[['ISIN']].merge(bse,left_on='ISIN',right_on='isin',how='left',validate='1:1')
    allowed={'quote':'cached positive quote diagnostic','no positive quote returned':'no positive quote in cached diagnostic','no provider instrument':'no mapped instrument in cached diagnostic'}
    counts={name:0 for name in [*allowed.values(),'not in cached diagnostic','unrecognized audit status']}
    for status in rows.status:
        name='not in cached diagnostic' if pd.isna(status) else allowed.get(status,'unrecognized audit status')
        counts[name]+=1
    return {'missing_history_equities':len(rows),'cached_diagnostic_counts':counts,
            'prices_published':False,'historical_observations_added':0,
            'limits':'Aggregate optional cached diagnostic only, not a public/live feed, current quote check or archived trading history. No prices, timestamps, personal holdings or provider credentials are emitted. A prior positive quote cannot fill a historical return series or establish public redistribution permission.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit',type=Path,required=True)
    args=parser.parse_args()
    directory=pd.read_csv(ROOT/'data/directory.csv',dtype=str,keep_default_na=False)
    audit=pd.read_csv(args.audit,dtype=str,keep_default_na=False)
    result=reconcile(directory,audit)
    (ROOT/'documentation/missing-history-source-diagnostic.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
