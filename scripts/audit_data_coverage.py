"""Reconcile missing-history equities against raw archived exchange observations."""
from pathlib import Path
import hashlib
import json
import sys
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]


def audit():
    directory=pd.read_csv(ROOT/'data/directory.csv',dtype=str,keep_default_na=False)
    active=directory[directory.Active.eq('True')&directory.Type.isin(['Company security','Alternate equity'])]
    missing=active[active.PriceDays.eq('0')].copy()
    counts={isin:{'raw_rows':0,'positive_volume_rows':0,'zero_volume_rows':0,'last_raw_day':''}for isin in missing.ISIN}
    paths=sorted((ROOT/'data/daily').glob('*.csv.gz'))
    venue_dates={'NSE':set(),'BSE':set()}
    for path in paths:
        day=path.name[:10];venue=path.name[11:14]
        if venue not in venue_dates:raise ValueError('Unexpected archive venue')
        venue_dates[venue].add(day)
        frame=pd.read_csv(path,usecols=['ISIN','TradDt','ClsPric','TtlTradgVol'],dtype={'ISIN':str})
        frame=frame[frame.ISIN.isin(counts)]
        frame=frame[frame.ClsPric.gt(0)&frame.ClsPric.lt(1e10)]
        for isin,group in frame.groupby('ISIN'):
            record=counts[isin]
            record['raw_rows']+=len(group)
            record['positive_volume_rows']+=int(group.TtlTradgVol.gt(0).sum())
            record['zero_volume_rows']+=int(group.TtlTradgVol.eq(0).sum())
            record['last_raw_day']=max(record['last_raw_day'],group.TradDt.max())
    rows=[]
    for row in missing.itertuples():
        detail=counts[row.ISIN]
        reason=('positive-volume raw trade missing after ingestion' if detail['positive_volume_rows'] else
                'only zero-volume archived closes' if detail['raw_rows'] and detail['raw_rows']==detail['zero_volume_rows'] else
                'no matched archived observation' if not detail['raw_rows'] else 'raw volume needs review')
        rows.append({'ISIN':row.ISIN,'Company':row.Company,'NSE':row.NSE,'BSE':row.BSE,**detail,'finding':reason})
    output=pd.DataFrame(rows)
    output.to_csv(ROOT/'documentation/missing-history-audit.csv',index=False)
    report={'method':'Exact ISIN reconciliation against every saved raw exchange archive; no symbol substitutions or price imputation',
        'active_equities':len(active),'unclassified_sectors':int(active.Sector.eq('Unclassified').sum()),
        'provisional_sectors':int(active.SectorSource.str.contains('provisional').sum()),
        'missing_history_equities':len(missing),'raw_archives':len(paths),
        'sessions_by_venue':{key:len(days)for key,days in venue_dates.items()},
        'one_venue_only_dates':sorted(venue_dates['NSE']^venue_dates['BSE']),
        'findings':output.finding.value_counts().to_dict(),
        'directory_sha256':hashlib.sha256((ROOT/'data/directory.csv').read_bytes()).hexdigest(),
        'limits':'Absence in this archive window does not prove a listing never traded. Zero-volume reported closes are not executed trades and remain excluded from valuations. Changed ISINs require separately verified corporate-action mappings.'}
    (ROOT/'documentation/data-coverage-audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    if output.positive_volume_rows.gt(0).any():raise ValueError('Investigate missing positive-volume observations')


if __name__=='__main__':audit()
