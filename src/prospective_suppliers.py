"""Observe disclosed links and freeze forward supplier-risk forecasts in SQLite."""
from contextlib import contextmanager
import hashlib
import json
import sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path
import pandas as pd
from .disclosed import disclosed_links
from .data_collection import ROOT

DB = ROOT / ".local/prospective-suppliers.sqlite3"
IST = timezone(timedelta(hours=5, minutes=30))


def quote_symbol(symbol):
    """Translate an NSE-style symbol to the Yahoo Finance quote symbol."""
    symbol = str(symbol or "").strip()
    if not symbol or symbol.startswith("^") or "." in symbol:
        return symbol
    return f"{symbol}.NS"


@contextmanager
def connect(path=DB):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS observations(
      id TEXT PRIMARY KEY, seen TEXT NOT NULL, evidence TEXT NOT NULL, initial INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS forecasts(
      id TEXT PRIMARY KEY REFERENCES observations(id), frozen TEXT NOT NULL,
      supplier TEXT NOT NULL, benchmark TEXT NOT NULL, probability REAL NOT NULL,
      protocol TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS results(
      id TEXT PRIMARY KEY REFERENCES forecasts(id), scored TEXT NOT NULL,
      entry TEXT NOT NULL, exit TEXT NOT NULL, excess REAL NOT NULL,
      outcome INTEGER NOT NULL, brier REAL NOT NULL, prices TEXT NOT NULL);
    CREATE TRIGGER IF NOT EXISTS freeze_forecast BEFORE UPDATE ON forecasts
      BEGIN SELECT RAISE(ABORT,'Forecasts are immutable'); END;
    CREATE TRIGGER IF NOT EXISTS freeze_result BEFORE UPDATE ON results
      BEGIN SELECT RAISE(ABORT,'Results are immutable'); END;
    """)
    try:
        with db:
            yield db
    finally:
        db.close()


def observe(path=DB):
    now = datetime.now(timezone.utc).isoformat()
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        initial = db.execute("SELECT count(*) FROM observations").fetchone()[0] == 0
        for row in disclosed_links():
            evidence = json.dumps(row, sort_keys=True)
            key = hashlib.sha256(evidence.encode()).hexdigest()
            db.execute("INSERT OR IGNORE INTO observations VALUES(?,?,?,?)",
                       (key, now, evidence, int(initial)))
    return initial


def freeze(path=DB):
    # Freeze a simple empirical comparator from the fixed retrospective training panel.
    train = pd.read_csv(ROOT / "documentation/customer-share-predictions.csv")
    rate = float(train.outcome.mean())
    directory = pd.read_csv(ROOT / "data/directory.csv", dtype=str, keep_default_na=False)
    tickers = dict(zip(directory.NSE, directory.NSE))
    digest = hashlib.sha256((ROOT/"documentation/customer-share-predictions.csv").read_bytes()).hexdigest()
    protocol = json.dumps(dict(version=1,model="historical event frequency",training_sha256=digest,
        horizon=20,threshold=-.05,entry="first benchmark close after local freeze date",
        population="newly observed automotive supplier disclosures",baseline_rate=rate))
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        for row in db.execute("SELECT * FROM observations WHERE initial=0").fetchall():
            evidence = json.loads(row["evidence"])
            if evidence["segment"] != "Automotive":
                continue
            ticker = tickers.get(evidence["supplier"], evidence["supplier"])
            db.execute("INSERT OR IGNORE INTO forecasts VALUES(?,?,?,?,?,?)",
                (row["id"],datetime.now(timezone.utc).isoformat(),ticker,
                 "^CNXAUTO",rate,protocol))


def score(prices, benchmark, frozen, horizon=20):
    local_day = datetime.fromisoformat(frozen).astimezone(IST).date().isoformat()
    dates = benchmark.dropna().index[benchmark.dropna().index > local_day][:horizon+1]
    if len(dates) != horizon+1:
        return None
    stock = prices.reindex(dates)
    if stock.isna().any() or (stock <= 0).any() or (benchmark.loc[dates] <= 0).any():
        return None
    excess = stock.iloc[-1]/stock.iloc[0] - benchmark[dates[-1]]/benchmark[dates[0]]
    return dates[0], dates[-1], float(excess), {
        "supplier_entry":float(stock.iloc[0]),"supplier_exit":float(stock.iloc[-1]),
        "benchmark_entry":float(benchmark[dates[0]]),"benchmark_exit":float(benchmark[dates[-1]])}


def evaluate(path=DB):
    import yfinance as yf
    today = datetime.now(IST).date().isoformat()
    with connect(path) as db:
        forecasts = db.execute("SELECT * FROM forecasts WHERE id NOT IN (SELECT id FROM results)").fetchall()
        for row in forecasts:
            start = datetime.fromisoformat(row["frozen"]).astimezone(IST).date().isoformat()
            # Current-day bars are excluded to avoid scoring on an incomplete session.
            if start >= today:
                continue
            supplier_quote = quote_symbol(row["supplier"])
            benchmark_quote = quote_symbol(row["benchmark"])
            data = yf.download([supplier_quote,benchmark_quote],start=start,end=today,
                auto_adjust=True,progress=False)["Close"]
            data.index = data.index.strftime("%Y-%m-%d")
            if supplier_quote not in data or benchmark_quote not in data:
                continue
            result = score(data[supplier_quote],data[benchmark_quote],row["frozen"])
            if result is None:
                continue
            entry,exit_day,excess,quotes = result
            outcome = int(excess < -.05)
            db.execute("INSERT OR IGNORE INTO results VALUES(?,?,?,?,?,?,?,?)",
                (row["id"],datetime.now(timezone.utc).isoformat(),entry,exit_day,excess,outcome,
                 (row["probability"]-outcome)**2,json.dumps(quotes)))


def run():
    from .supplier_discovery import run as discover
    print("Supplier discovery",discover())
    observe()
    freeze()
    evaluate()
    with connect() as db:
        status = {table:db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                  for table in ("observations","forecasts","results")}
    print("Prospective supplier ledger",status)
    return status


if __name__ == "__main__":
    run()
