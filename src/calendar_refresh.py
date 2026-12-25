"""Bounded public calendar checks and repeatable imports of official CSV exports."""
import csv
from datetime import date, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import requests

from .corporate_actions import OUTPUT, SOURCES, calendar_snapshot, save_export
from .storage import DATA

ENDPOINTS={
    "NSE":"https://www.nseindia.com/api/corporates-corporateActions",
    "BSE":"https://api.bseindia.com/BseIndiaAPI/api/CorporateAction/w",
}


def request_calendar(venue, start, end, directory, output=OUTPUT):
    if venue=="NSE":
        parameters={"index":"equities","from_date":start.strftime("%d-%m-%Y"),"to_date":end.strftime("%d-%m-%Y")}
    else:
        parameters={"strCat":"-1","strPrevDate":start.strftime("%d%m%Y"),"strScrip":"","strSearch":"P","strToDate":end.strftime("%d%m%Y")}
    response=requests.get(ENDPOINTS[venue],params=parameters,headers={"User-Agent":"RippleRisk research calendar check","Accept":"application/json","Referer":SOURCES[venue]},timeout=20,allow_redirects=False)
    if response.status_code in (401,403,429):
        return False, f"HTTP {response.status_code}; source unavailable"
    response.raise_for_status()
    payload=response.json()
    rows=payload.get("Table") if isinstance(payload,dict) else payload
    if not isinstance(rows,list) or not rows or not all(isinstance(row,dict) for row in rows):
        return False,"No verified calendar records returned"
    fields=list(dict.fromkeys(key for row in rows for key in row))
    with TemporaryDirectory(dir=directory) as temporary:
        path=Path(temporary)/f"{venue}.csv"
        with path.open("w",encoding="utf-8",newline="") as file:
            writer=csv.DictWriter(file,fieldnames=fields); writer.writeheader();writer.writerows(rows)
        result=save_export(path,venue,output=output)
    return True,f"{result['accepted']} matched records"


def refresh(output=OUTPUT,folder=None):
    folder=folder or OUTPUT.parent/"corporate-imports";folder.mkdir(parents=True,exist_ok=True)
    for venue in SOURCES:
        for path in sorted(folder.glob(f"{venue}-*.csv")):
            try:
                result=save_export(path,venue,output=output)
                path.rename(path.with_suffix(".imported"))
                print(venue,"imported",result["accepted"],flush=True)
            except (ValueError,OSError):
                print(venue,"calendar export needs review",flush=True)
    today=date.today()
    ranges=calendar_snapshot("",output)["recorded_ranges"]
    earliest=date.fromisoformat(json.loads((DATA/"coverage.json").read_text())["start"])
    status={}
    for venue in SOURCES:
        status[venue]={"checked_on":today.isoformat(),"recent":"unavailable","historical":"waiting"}
        try:
            ok,message=request_calendar(venue,today-timedelta(days=14),today+timedelta(days=30),folder,output=output)
            status[venue]["recent"]=message
            print(venue,"recent calendar",message,flush=True)
            if not ok:
                continue
            boundary=date.fromisoformat(ranges.get(venue,{}).get("earliest_ex_date",today.isoformat()))
            if boundary>earliest:
                end=boundary-timedelta(days=1)
                start=max(earliest,end-timedelta(days=59))
                _,message=request_calendar(venue,start,end,folder,output=output)
                status[venue]["historical"]=message
                print(venue,"earlier calendar",message,flush=True)
        except (requests.RequestException,ValueError,OSError,KeyError):
            print(venue,"calendar unavailable; verified records retained",flush=True)
    path=OUTPUT.parent/"calendar-refresh-status.json"
    stage=path.with_suffix(".tmp");stage.write_text(json.dumps(status,indent=2),encoding="utf-8");stage.replace(path)


if __name__=="__main__":
    refresh()
