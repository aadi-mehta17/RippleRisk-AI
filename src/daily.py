"""Download public UDiFF cash market closes. Keep venue, date and ISIN intact."""
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
import time
import requests
import pandas as pd
from .data_collection import ROOT

DATA=ROOT/"data"
DAILY=DATA/"daily"
HEADERS={"User-Agent":"Mozilla/5.0","Referer":"https://www.bseindia.com/"}


def parse(content, venue, day):
    cols=["TradDt","ISIN","TckrSymb","SctySrs","FinInstrmId","ClsPric","TtlTradgVol"]
    frame=pd.read_csv(BytesIO(content),usecols=cols,dtype=str,compression="zip" if venue=="NSE" else None)
    if len(frame)<100 or not frame.TradDt.eq(str(day)).all():
        raise ValueError("Wrong date or incomplete file")
    frame=frame[cols].copy()
    frame["Exchange"]=venue
    frame["ClsPric"]=pd.to_numeric(frame.ClsPric,errors="coerce")
    frame["TtlTradgVol"]=pd.to_numeric(frame.TtlTradgVol,errors="coerce")
    return frame[frame.ISIN.notna() & frame.ClsPric.between(0,1e10,inclusive="neither")]


def fetch(days=10):
    today=date.today()
    fetch_dates(today-timedelta(days=offset) for offset in range(days))


def retry_paired_gaps(limit=10):
    nse={date.fromisoformat(path.name[:10]) for path in DAILY.glob("????-??-??-NSE.csv.gz")}
    bse={date.fromisoformat(path.name[:10]) for path in DAILY.glob("????-??-??-BSE.csv.gz")}
    gaps=sorted(nse^bse)
    if gaps:
        offset=(date.today().toordinal()//7*limit)%len(gaps)
        fetch_dates((gaps[offset:]+gaps[:offset])[:limit])
    print("One-venue archive dates identified",len(gaps),flush=True)


def fetch_dates(days):
    DAILY.mkdir(exist_ok=True)
    unavailable=set()
    attempts=[]
    downloaded=[]
    with requests.Session() as client:
        for day in days:
            for venue in ("NSE","BSE"):
                if venue in unavailable:continue
                path=DAILY/f"{day}-{venue}.csv.gz"
                if path.exists():continue
                stem=f"BhavCopy_{venue}_CM_0_0_0_{day:%Y%m%d}_F_0000"
                url=("https://nsearchives.nseindia.com/content/cm/"+stem+".csv.zip" if venue=="NSE"
                     else "https://www.bseindia.com/download/BhavCopy/Equity/"+stem+".CSV")
                try:
                    r=client.get(url,headers=HEADERS,timeout=12)
                    if r.status_code in (401,403,429):
                        unavailable.add(venue)
                        attempts.append({'day':str(day),'venue':venue,'http_status':r.status_code,'result':'source_unavailable'})
                        print(venue,"source unavailable; stopping this venue for the current run",r.status_code,flush=True)
                        continue
                    if not r.ok or r.content.lstrip().startswith(b"<"):
                        attempts.append({'day':str(day),'venue':venue,'http_status':r.status_code,'result':'not_available'})
                        print(day,venue,"unavailable",r.status_code,flush=True)
                        continue
                    df=parse(r.content,venue,day)
                    if len(df)<100:raise ValueError("Too few prices")
                    temp=path.with_suffix(".tmp")
                    df.to_csv(temp,index=False,compression="gzip")
                    temp.replace(path)
                    downloaded.append(path.name)
                    attempts.append({'day':str(day),'venue':venue,'http_status':r.status_code,'result':'downloaded'})
                except (requests.RequestException,ValueError,OSError) as error:
                    attempts.append({'day':str(day),'venue':venue,'result':'failed','error_type':type(error).__name__})
                    print(day,venue,str(error)[:100],flush=True)
                finally:time.sleep(.32)
    return {'downloaded':downloaded,'attempts':attempts}

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--days",type=int,default=10)
    parser.add_argument("--retry-paired",action="store_true")
    args=parser.parse_args()
    if args.retry_paired:
        retry_paired_gaps()
    else:
        fetch(args.days)
