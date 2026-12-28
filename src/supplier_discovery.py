"""Discover supplier filings and register disruption candidates from exchange feeds."""
import hashlib
import json
import re
from datetime import datetime, timezone
import pandas as pd
from .data_collection import ROOT
from .prospective_suppliers import connect, DB, IST

RELATION = re.compile(r"\b(supplier|customer|supply agreement|supply contract|purchase order|awarded.{0,25}contract|vendor|component maker|component manufacturer|revenue concentration)\b",re.I)
DISRUPTION = re.compile(r"\b(recall|production halt|plant shutdown|temporary shutdown|suspension of operations|disruption of operations|fire accident)\b",re.I)
UNCERTAIN = re.compile(r"\b(no|not|denies|clarification|resumed|resumption|withdrawn)\b",re.I)


def setup(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS discovery_state(id INTEGER PRIMARY KEY, started TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS filing_discovery(
      id TEXT PRIMARY KEY, first_seen TEXT NOT NULL, published TEXT NOT NULL,
      issuer TEXT NOT NULL, source TEXT NOT NULL, excerpt TEXT NOT NULL,
      candidate TEXT NOT NULL, initial INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS disruption_events(
      id TEXT PRIMARY KEY, detected TEXT NOT NULL, issuer TEXT NOT NULL,
      kind TEXT NOT NULL, eligible INTEGER NOT NULL, reason TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS event_forecasts(
      id TEXT PRIMARY KEY, event_id TEXT NOT NULL, link_id TEXT NOT NULL,
      forecast_id TEXT NOT NULL UNIQUE);
    """)


def ingest(frames, directory, path=DB):
    now = datetime.now(timezone.utc)
    symbol_by_isin = dict(zip(directory.ISIN,directory.NSE))
    with connect(path) as db:
        setup(db)
        db.execute("BEGIN IMMEDIATE")
        initial = db.execute("SELECT count(*) FROM discovery_state").fetchone()[0] == 0
        db.execute("INSERT OR IGNORE INTO discovery_state VALUES(1,?)",(now.isoformat(),))
        for row in pd.concat(frames).drop_duplicates(["url"]).fillna("").to_dict("records"):
            searchable = " ".join(str(row.get(field, "")) for field in
                                  ("company", "event", "tone", "url", "excerpt"))
            if not (RELATION.search(searchable) or DISRUPTION.search(searchable)):
                continue
            issuer = symbol_by_isin.get(row["isin"],"")
            key = hashlib.sha256(row["url"].encode()).hexdigest()
            candidate = "disruption" if DISRUPTION.search(searchable) else "supplier disclosure"
            db.execute("INSERT OR IGNORE INTO filing_discovery VALUES(?,?,?,?,?,?,?,?)",
                (key,now.isoformat(),row["date"],issuer,row["url"],row["excerpt"],candidate,int(initial)))
            if candidate != "disruption":
                continue
            published = datetime.fromisoformat(row["date"]).replace(tzinfo=IST)
            recent = 0 <= (now-published).total_seconds() <= 48*3600
            eligible = not initial and recent and bool(issuer) and not UNCERTAIN.search(searchable)
            reason = "Eligible for existing-link forecasts" if eligible else "Initial inventory, stale filing, unknown issuer or ambiguous wording"
            kind = "recall" if re.search(r"\brecall\b",searchable,re.I) else "production"
            db.execute("INSERT OR IGNORE INTO disruption_events VALUES(?,?,?,?,?,?)",
                (key,now.isoformat(),issuer,kind,int(bool(eligible)),reason))


def freeze_events(path=DB):
    train_path=ROOT/"documentation/customer-share-predictions.csv"
    train=pd.read_csv(train_path)
    rate=float(train.outcome.mean())
    directory = pd.read_csv(ROOT / "data/directory.csv", dtype=str, keep_default_na=False)
    tickers = dict(zip(directory.NSE, directory.NSE))
    with connect(path) as db:
        setup(db)
        db.execute("BEGIN IMMEDIATE")
        events=db.execute("SELECT * FROM disruption_events WHERE eligible=1").fetchall()
        links=db.execute("SELECT * FROM observations").fetchall()
        for event in events:
            for saved in links:
                evidence=json.loads(saved["evidence"])
                if evidence["customer"] != event["issuer"] or evidence["segment"]!="Automotive":
                    continue
                # The relation must have been recorded before the event was detected.
                if saved["seen"] >= event["detected"]:
                    continue
                key=hashlib.sha256((event["id"]+saved["id"]).encode()).hexdigest()
                protocol=json.dumps(dict(version=1,cohort="disruption",event=event["id"],link=saved["id"],
                    kind=event["kind"],model="historical frequency",threshold=-.05,horizon=20,
                    training_sha256=hashlib.sha256(train_path.read_bytes()).hexdigest()))
                ticker = tickers.get(evidence["supplier"], evidence["supplier"])
                db.execute("INSERT OR IGNORE INTO forecasts VALUES(?,?,?,?,?,?)",
                    (key,datetime.now(timezone.utc).isoformat(),ticker,"^CNXAUTO",rate,protocol))
                db.execute("INSERT OR IGNORE INTO event_forecasts VALUES(?,?,?,?)",(key,event["id"],saved["id"],key))


def run(path=DB):
    frames=[pd.read_parquet(ROOT/f"data/announcements_{venue}.parquet") for venue in ("NSE","BSE")]
    directory=pd.read_csv(ROOT/"data/directory.csv",dtype=str,keep_default_na=False)
    ingest(frames,directory,path)
    freeze_events(path)
    with connect(path) as db:
        return {name:db.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
                for name in ("filing_discovery","disruption_events","event_forecasts")}


if __name__=="__main__":
    print(run())
