"""Normalize an exchange corporate-action export without inferring adjustments."""
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
import re

from .storage import DATA, ROOT

OUTPUT = ROOT / ".local" / "corporate-actions.json"
PUBLIC_OUTPUT = DATA / "corporate_actions_public.json"
SOURCES = {
    "NSE": "https://data.nseindia.com/corporate-actions",
    "BSE": "https://www.bseindia.com/corporates/corporate_act",
}


def field(label):
    return re.sub(r"[^a-z0-9]+","",label.casefold())


def date_value(raw):
    try:
        return datetime.fromisoformat(raw).date().isoformat()
    except ValueError:
        pass
    for pattern in ("%Y-%m-%d","%d-%b-%Y","%d %b %Y","%d-%m-%Y","%d/%m/%Y"):
        try:
            return datetime.strptime(raw,pattern).date().isoformat()
        except ValueError:
            continue
    return None


def read_export(path, venue, directory=None):
    with (directory or DATA/"directory.csv").open(encoding="utf-8-sig",newline="") as source:
        listings=list(csv.DictReader(source))
    candidates={}
    for row in listings:
        key=row["NSE" if venue=="NSE" else "BSE"].strip().upper()
        if key and re.fullmatch(r"IN[A-Z0-9]{9}[0-9]",row["ISIN"]):
            candidates.setdefault(key,set()).add(row["ISIN"])
    with path.open(encoding="utf-8-sig",newline="") as source:
        reader=csv.DictReader(source)
        headers={field(h):h for h in reader.fieldnames or []}
        def key(*aliases,required=True):
            result=next((headers[h] for h in aliases if h in headers),None)
            if required and not result:
                raise ValueError("Missing corporate-action column: "+"/".join(aliases))
            return result
        ticker=(key("symbol","tickersymbol","nse","securitysymbol") if venue=="NSE"
                else key("scripcode","scripcd","securitycode","bsecode","bse"))
        ex=key("exdate","exdt","exdividenddate")
        purpose=key("purpose","subject","corporateaction","action")
        isin_column=key("isin","isincode",required=False)
        rows=[]
        unmatched=invalid=0
        for record in reader:
            identity=(record.get(ticker) or "").strip().upper()
            matches=candidates.get(identity,set())
            supplied=(record.get(isin_column) or "").strip().upper()
            if len(matches)!=1 or (supplied and supplied not in matches):
                unmatched+=1
                continue
            day=date_value((record.get(ex) or "").strip())
            event=" ".join((record.get(purpose) or "").split())[:240]
            if not day or not event:
                invalid+=1
                continue
            rows.append({"venue":venue,"isin":next(iter(matches)),"ex_date":day,
                         "purpose":event,"source":SOURCES[venue]})
    distinct={(r["isin"],r["ex_date"],r["purpose"]):r for r in rows}
    return list(distinct.values()), {"accepted":len(distinct),"unmatched":unmatched,"invalid":invalid}


def records(isin, path=OUTPUT):
    return calendar_snapshot(isin,path)["items"]


def calendar_snapshot(isin, path=OUTPUT):
    rows=json.loads(path.read_text(encoding="utf8")) if path.is_file() else []
    if path==OUTPUT and PUBLIC_OUTPUT.is_file():
        public=json.loads(PUBLIC_OUTPUT.read_text(encoding="utf8"))
        indexed={(r["venue"],r["isin"],r["ex_date"],r["purpose"]):r for r in [*public,*rows]}
        rows=sorted(indexed.values(),key=lambda row:row["ex_date"],reverse=True)
    ranges={}
    for venue in SOURCES:
        dates=[row["ex_date"] for row in rows if row["venue"]==venue]
        if dates:
            ranges[venue]={"earliest_ex_date":min(dates),"latest_ex_date":max(dates),"records":len(dates)}
    return {"items":[row for row in rows if row["isin"]==isin],"recorded_ranges":ranges}


def save_export(path, venue, output=OUTPUT):
    rows, audit=read_export(path,venue)
    if not rows:
        raise ValueError("No matched corporate actions. The previous reference was preserved.")
    previous=json.loads(output.read_text(encoding="utf8")) if output.is_file() else []
    indexed={(r["venue"],r["isin"],r["ex_date"],r["purpose"]):r for r in [*previous,*rows]}
    output.parent.mkdir(parents=True,exist_ok=True)
    stage=output.with_suffix(".tmp")
    stage.write_text(json.dumps(sorted(indexed.values(),key=lambda row:row["ex_date"],reverse=True),
                                ensure_ascii=False),encoding="utf8")
    stage.replace(output)
    return audit


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("venue",choices=sorted(SOURCES))
    parser.add_argument("file",type=Path)
    args=parser.parse_args()
    print(save_export(args.file,args.venue))
