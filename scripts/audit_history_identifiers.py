"""Audit code-level history candidates without joining or inventing prices."""
from pathlib import Path
import hashlib
import json
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]


def inspect(directory, files):
    missing=directory[directory.Active.eq('True')&directory.Type.isin(['Company security','Alternate equity'])&directory.PriceDays.eq('0')]
    references={r.ISIN:r for r in missing.itertuples()}
    codes={}
    for r in missing.itertuples():
        for code in r.BSE.split(' / '):
            if code:codes.setdefault(code,set()).add(r.ISIN)
    observations={};digest=hashlib.sha256()
    for path in sorted(files):
        digest.update(path.name.encode());digest.update(hashlib.sha256(path.read_bytes()).digest())
        frame=pd.read_csv(path,dtype={'FinInstrmId':str,'ISIN':str,'TckrSymb':str},keep_default_na=False)
        frame=frame[frame.FinInstrmId.isin(codes)].copy()
        price=pd.to_numeric(frame.ClsPric,errors='coerce')
        frame=frame[price.gt(0)&price.lt(1e10)]
        for (code,raw_isin),group in frame.groupby(['FinInstrmId','ISIN'],dropna=False):
            for expected in codes[code]:
                key=(expected,code,raw_isin)
                row=observations.setdefault(key,{'raw_rows':0,'positive_volume_rows':0,'first_raw_day':'9999','last_raw_day':'','symbols':set()})
                row['raw_rows']+=len(group)
                row['positive_volume_rows']+=int(pd.to_numeric(group.TtlTradgVol,errors='coerce').gt(0).sum())
                row['first_raw_day']=min(row['first_raw_day'],group.TradDt.min())
                row['last_raw_day']=max(row['last_raw_day'],group.TradDt.max())
                row['symbols'].update(group.TckrSymb)
    candidates=[{'directory_isin':isin,'bse_code':code,'raw_isin':raw_isin,
                 **{k:v for k,v in row.items()if k!='symbols'},'symbols':' / '.join(sorted(row['symbols'])),
                 'mapping_status':'same ISIN requires ingestion review' if raw_isin==isin else 'different/blank ISIN; primary corporate-action evidence required'}
                for (isin,code,raw_isin),row in sorted(observations.items())]
    results=[]
    for isin,r in references.items():
        found=[x for x in candidates if x['directory_isin']==isin]
        conflict='Active' in r.BSE_status and 'Suspended' in r.BSE_status
        results.append({'ISIN':isin,'Company':r.Company,'BSE':r.BSE,'BSE_group':r.BSE_group,
                        'cached_BSE_status':r.BSE_status,'cached_reference_conflict':conflict,
                        'code_matched_rows':sum(x['raw_rows']for x in found),
                        'code_positive_volume_rows':sum(x['positive_volume_rows']for x in found),
                        'positive_current_isin_rows':sum(x['positive_volume_rows']for x in found if x['raw_isin']==isin),
                        'different_or_blank_raw_isins':' / '.join(sorted({x['raw_isin']or'(blank)'for x in found if x['raw_isin']!=isin})),
                        'action':'Review cached listing-status conflict; retain missing price' if conflict else 'Retain missing price; no identity/price substitution'})
    return results,candidates,digest.hexdigest()


def audit():
    path=ROOT/'data/directory.csv';directory=pd.read_csv(path,dtype=str,keep_default_na=False)
    files=list((ROOT/'data/daily').glob('*-BSE.csv.gz'))
    rows,candidates,digest=inspect(directory,files)
    pd.DataFrame(rows).to_csv(ROOT/'documentation/history-identifier-review.csv',index=False)
    fields=['directory_isin','bse_code','raw_isin','raw_rows','positive_volume_rows','first_raw_day','last_raw_day','symbols','mapping_status']
    pd.DataFrame(candidates,columns=fields).to_csv(ROOT/'documentation/history-identifier-candidates.csv',index=False)
    report={'method':'Supplement the all-venue exact-ISIN audit with every saved BSE security code, allowing alternate/blank raw ISINs only as review candidates. No automatic corporate-action or price mapping.',
            'missing_history_equities':len(rows),'bse_archives':len(files),'raw_code_identity_candidates':len(candidates),
            'code_positive_volume_rows':sum(r['code_positive_volume_rows']for r in rows),
            'cached_reference_conflicts':[{'ISIN':r['ISIN'],'Company':r['Company'],'status':r['cached_BSE_status']}for r in rows if r['cached_reference_conflict']],
            'groups':pd.Series([r['BSE_group']for r in rows]).value_counts().to_dict(),
            'directory_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bse_archive_inventory_sha256':digest,
            'limits':'A cached Active listing is not an executed trade. Conflicting cached status does not establish current suspension. Absence in this saved window is not evidence that a security never traded. Other-ISIN matches would require dated primary corporate-action evidence; NSE identifiers are a separate namespace. No price, security type or active status was changed.'}
    (ROOT/'documentation/history-identifier-review.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    if any(r['positive_current_isin_rows']for r in rows):raise ValueError('Investigate current-ISIN trades omitted from history')


if __name__=='__main__':audit()
