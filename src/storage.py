"""Local SQLite storage. Market rebuilds never replace saved portfolios."""
import json
import sqlite3
from contextlib import closing
import pandas as pd
from .data_collection import ROOT, SYMBOLS

DATA = ROOT / "data"
DB = ROOT / ".local" / "ripple.sqlite3"
FILES = ["directory.csv", "coverage.json", "closes.parquet", "study_prices.csv",
         "extended_prices.csv", "expanded.csv", "largecaps.csv"]


def connect(path, *, check_same_thread=True):
    db = sqlite3.connect(path, timeout=20, check_same_thread=check_same_thread)
    db.row_factory = sqlite3.Row
    return db


def version():
    return "2:" + ",".join(str((DATA / f).stat().st_mtime_ns) for f in FILES)


def initialize(path=DB):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE IF NOT EXISTS portfolios(id TEXT PRIMARY KEY, body TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS snapshot(version TEXT, coverage TEXT)")
        from .library import ensure_lists
        ensure_lists(db)
        stamp = version()
        if db.execute("SELECT 1 FROM snapshot WHERE version=?", (stamp,)).fetchone():
            db.execute("CREATE INDEX IF NOT EXISTS prices_exchange_day ON prices(exchange,day)")
            return
        stocks = pd.read_csv(DATA / FILES[0], dtype=str, keep_default_na=False)
        coverage = json.loads((DATA / FILES[1]).read_text())
        closes = pd.read_parquet(DATA / FILES[2])
        frames = [pd.read_csv(DATA / f, index_col="Date") for f in FILES[3:]]
        frames[0] = frames[0][SYMBOLS]
        adjusted = pd.concat(frames, axis=1, verify_integrity=True)
        if adjusted.isna().any().any() or not adjusted.index.is_unique:
            raise ValueError("Invalid adjusted history")
        stocks["eligible"] = (stocks.Active.eq("True") & stocks.Type.isin(
            ["Company security", "Alternate equity"])).astype(int)
        stocks["simulation"] = (stocks.NSE.isin(adjusted.columns) &
                                 stocks.NSE_status.str.contains("Trading list")).astype(int)
        if stocks.eligible.sum() != coverage["active"] or stamp != version():
            raise ValueError("Market files changed or counts disagree. Retry after refresh.")
        stocks["id"] = stocks.ISIN.where(stocks.ISIN.str.len().eq(12), "BSE-" + stocks.BSE)
        # Some exchange snapshots contain a repeated BSE-only listing. Keep
        # both rows, but make the API identifiers deterministic and unique.
        duplicate_number = stocks.groupby("id", sort=False).cumcount()
        stocks.loc[duplicate_number.gt(0), "id"] = (
            stocks.loc[duplicate_number.gt(0), "id"] + "-" +
            (duplicate_number[duplicate_number.gt(0)] + 1).astype(str)
        )
        fields = ["id","ISIN","Company","NSE","BSE","BSE_ID","Sector","Industry","SectorSource","Evidence",
                  "Type","NSE_status","BSE_status","PriceDays","LastTrade","eligible","simulation"]
        with db:
            db.execute("BEGIN IMMEDIATE")
            for table in ("stocks","prices","adjusted"):
                db.execute("DROP TABLE IF EXISTS " + table)
            db.execute("""CREATE TABLE stocks(id TEXT PRIMARY KEY, isin TEXT, company TEXT,
                nse TEXT, bse TEXT, bse_symbol TEXT, sector TEXT, industry TEXT, sector_source TEXT, sector_evidence TEXT,
                kind TEXT, nse_status TEXT, bse_status TEXT, price_days INTEGER, last_trade TEXT,
                eligible INTEGER, simulation INTEGER)""")
            db.executemany("INSERT INTO stocks VALUES (" + ",".join("?" * len(fields)) + ")",
                           stocks[fields].itertuples(index=False, name=None))
            db.execute("""CREATE TABLE prices(isin TEXT, exchange TEXT, day TEXT, close REAL,
                volume INTEGER, PRIMARY KEY(isin,exchange,day)) WITHOUT ROWID""")
            db.executemany("INSERT INTO prices VALUES (?,?,?,?,?)",
                closes[["ISIN","Exchange","TradDt","ClsPric","TtlTradgVol"]].itertuples(index=False,name=None))
            db.execute("CREATE INDEX prices_exchange_day ON prices(exchange,day)")
            db.execute("""CREATE TABLE adjusted(symbol TEXT,day TEXT,close REAL,
                PRIMARY KEY(symbol,day)) WITHOUT ROWID""")
            db.executemany("INSERT INTO adjusted VALUES (?,?,?)",
                ((s,day,float(v)) for s in adjusted for day,v in adjusted[s].items()))
            db.execute("DELETE FROM snapshot")
            db.execute("INSERT INTO snapshot VALUES (?,?)", (stamp,json.dumps(coverage)))


if __name__ == "__main__":
    initialize()
