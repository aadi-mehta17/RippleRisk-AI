"""Public issuer filings with conservative, transparent event tags."""
from datetime import datetime
from html import unescape
from urllib.parse import urlsplit
import re
import requests
import pandas as pd
from defusedxml import ElementTree
from .daily import DATA, HEADERS

FEEDS={"NSE":"https://nsearchives.nseindia.com/content/RSS/Online_announcements.xml",
       "BSE":"https://www.bseindia.com/data/xml/announcements.xml"}
HOSTS={"NSE":{"nsearchives.nseindia.in","nsearchives.nseindia.com","www.nseindia.com","archives.nseindia.com"},
       "BSE":{"www.bseindia.com","bseindia.com"}}
RULES=[
    ("Operational disruption",r"\b(fire accident|temporary shutdown|temporary closure of (?:plant|factory)|loss of production|disruption of operations|suspension of operations|plant shutdown|production halt)\b","Adverse"),
    ("Cyber incident",r"\b(cyber attack|cyberattack|ransomware attack|data breach|security breach)\b","Adverse"),
    ("Credit event",r"\b(downgraded|rating downgrade|default in repayment|insolvency proceedings initiated)\b","Adverse"),
    ("Credit improvement",r"\b(rating upgraded|credit rating upgrade|upgrade in credit rating)\b","Favourable"),
    ("New business",r"\b(receipt of (?:a |an )?(?:work |purchase )?order|bagged (?:a |an )?order|secured (?:a |an )?(?:new )?contract|awarded (?:a |an )?contract)\b","Favourable"),
    ("Operations resumed",r"\b(resumption of operations|resumed production|recommencement of operations)\b","Favourable"),
    ("Trading window",r"trading window","Neutral"),
    ("Financial results",r"financial results|quarterly results","Neutral"),
    ("Management",r"resignation|appointment of","Neutral"),
    ("Corporate action",r"dividend|bonus shares|share split|stock split|rights issue","Neutral"),
    ("Meeting",r"meeting|postal ballot","Neutral"),
    ("Compliance",r"regulation|disclosure|compliance","Neutral")]


def classify(text):
    text=text.casefold()
    matches=[(label,tone) for label,pattern,tone in RULES if re.search(pattern,text)]
    if not matches:
        return "Other","Unclear"
    if re.search(r"\b(no|not|denies|clarification|cancelled|withdrawn|tax|penalty|court)\b",text) or len({t for _,t in matches if t!="Neutral"})>1:
        return matches[0][0],"Unclear"
    return matches[0]


def parse_feed(content,venue,directory):
    if len(content)>12_000_000:
        raise ValueError("Oversized feed")
    active=directory[directory.Active.eq("True") & directory.Type.isin(["Company security","Alternate equity"])]
    def norm(t):
        return re.sub("[^a-z0-9]","",t.lower().replace("limited","ltd"))
    names=active.Company.map(norm)
    lookup=dict(zip(names[~names.duplicated(False)],active.ISIN[~names.duplicated(False)]))
    bse=dict(zip(active.BSE,active.ISIN))
    rows=[]
    for item in ElementTree.fromstring(content).findall(".//item"):
        title=unescape(item.findtext("title") or "").strip()
        url=(item.findtext("link") or "").strip()
        if not title or urlsplit(url).scheme!="https" or urlsplit(url).hostname not in HOSTS[venue]:
            continue
        try:
            stamp=datetime.strptime(item.findtext("pubDate","").strip(),"%d-%b-%Y %H:%M:%S")
        except ValueError:
            continue
        code=item.findtext("scripcode","").strip()
        isin=bse.get(code,"") if venue=="BSE" and code else lookup.get(norm(title),"") if venue=="NSE" else ""
        desc=" ".join(re.sub(r"<[^>]*>"," ",unescape(item.findtext("description","") or "")).split())
        tag,tone=classify(desc)
        rows.append(dict(venue=venue,company=title,isin=isin,date=stamp.isoformat(),event=tag,tone=tone,url=url,excerpt=desc[:500]))
    if not rows:
        raise ValueError("Empty exchange feed")
    return pd.DataFrame(rows).drop_duplicates(["venue","company","date","url"])


def collect(offline=False):
    directory=pd.read_csv(DATA/"directory.csv",dtype=str,keep_default_na=False)
    for venue,url in FEEDS.items():
        try:
            if offline:
                content=(DATA/"raw"/("feed.xml" if venue=="NSE" else "bsefeed.xml")).read_bytes()
            else:
                response=requests.get(url,headers=HEADERS,timeout=20)
                response.raise_for_status()
                content=response.content
            df=parse_feed(content,venue,directory)
            target=DATA/f"announcements_{venue}.parquet"
            archived=DATA/"raw"/("feed.xml" if venue=="NSE" else "bsefeed.xml")
            if archived.exists() and not offline:
                seed=parse_feed(archived.read_bytes(),venue,directory)
                df=pd.concat([seed.loc[seed['isin'].ne('')],df],ignore_index=True)
            if target.exists():
                prior=pd.read_parquet(target)
                if df.date.max()<prior.date.max():
                    raise ValueError("Stale announcement feed")
                # Retain equity filing history for later observed-return analysis.
                df=pd.concat([prior.loc[prior['isin'].ne('')],df],ignore_index=True).drop_duplicates(
                    ["venue","company","date","url"],keep="last").fillna("")
            temp=target.with_suffix(".tmp")
            df.to_parquet(temp,index=False)
            temp.replace(target)
            print(venue,len(df),df.date.max(),df.tone.value_counts().to_dict())
        except (requests.RequestException,ValueError,OSError,ElementTree.ParseError) as error:
            print(venue,"feed unchanged",str(error)[:100])


def read_feeds():
    files=list(DATA.glob("announcements_*.parquet"))
    if not files:
        return pd.DataFrame(columns=["venue","company","isin","date","event","tone","url","excerpt"])
    data=pd.concat([pd.read_parquet(f) for f in files],ignore_index=True).sort_values("date",ascending=False)
    if "excerpt" not in data:
        data["excerpt"]=""
    return data.fillna("")


if __name__=="__main__":
    collect()
