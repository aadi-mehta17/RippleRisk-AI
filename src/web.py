"""Local single-origin server for the exported Figma application."""
from contextlib import closing
import hashlib
from functools import lru_cache
import json
from math import sqrt
from statistics import stdev
from fastapi import Query, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware
from .api import create_app, Allocation, eligible
from .storage import DB, ROOT, connect
from .market_quality import audit, quote_coverage
from .corporate_actions import calendar_snapshot

app = create_app(accounts=True)
app.add_middleware(GZipMiddleware, minimum_size=2000, compresslevel=3)


@app.get("/api/sharing/status")
def sharing_status():
    from .share_maintenance import read_status
    return read_status()


@lru_cache(maxsize=1)
def catalog(version):
    with closing(connect(DB)) as db:
        db.execute("BEGIN")
        stats = json.loads(db.execute("SELECT coverage FROM snapshot").fetchone()[0])
        rows = [dict(row) for row in db.execute(
            "SELECT * FROM stocks WHERE eligible=1 ORDER BY company COLLATE NOCASE,id")]
        dates = {venue: [r[0] for r in db.execute(
            "SELECT DISTINCT day FROM prices WHERE exchange=? ORDER BY day DESC LIMIT 61",(venue,))]
            for venue in ("NSE","BSE")}
        quotes = {}
        for venue,days in dates.items():
            for row in db.execute("SELECT isin,day,close,volume FROM prices WHERE exchange=? AND day>=?",
                                  (venue,days[-1])):
                quotes.setdefault((row["isin"],venue),{})[row["day"]] = (row["close"],row["volume"])
        for r in rows:
            venues = []
            if "Trading list" in r["nse_status"]:
                venues.append("NSE")
            if "Active" in r["bse_status"]:
                venues.append("BSE")
            r["exchanges"] = venues
            r["quotes"] = {}
            for venue in venues:
                days = dates[venue]
                book = quotes.get((r["isin"],venue),{})
                if days[0] not in book:
                    continue
                price, volume = book[days[0]]
                def change(n):
                    if n<len(days) and days[n] in book and book[days[n]][0]:
                        return price/book[days[n]][0]-1
                volatility = drawdown = None
                if len(days)==61 and all(day in book for day in days):
                    closes = [book[day][0] for day in reversed(days)]
                    returns = [current/previous-1 for previous,current in zip(closes,closes[1:])]
                    volatility = stdev(returns)*sqrt(252)
                    peak = closes[0]
                    drawdown = 0.0
                    for value in closes:
                        peak=max(peak,value)
                        drawdown=max(drawdown,1-value/peak)
                r["quotes"][venue] = dict(price=price,volume=volume,move=change(1),
                    week=change(5),month=change(20),trend=[book[d][0] for d in days[:7][::-1] if d in book],
                    raw_volatility60=volatility,raw_drawdown60=drawdown)
        stats["directory"] = db.execute("SELECT count(*) FROM stocks").fetchone()[0]
        stats["quoted_equities"] = sum(bool(r["quotes"]) for r in rows)
    return json.dumps(dict(coverage=stats,items=rows,revision=hashlib.sha256(version.encode()).hexdigest()[:20]),allow_nan=False,separators=(",",":")).encode()


@app.get("/api/workspace")
def workspace():
    with closing(connect(DB)) as db:
        stamp = db.execute("SELECT version FROM snapshot").fetchone()[0]
    return Response(catalog(stamp),media_type="application/json")


@app.get("/api/market/quality")
def market_quality():
    with closing(connect(DB)) as db:
        stamp=db.execute("SELECT version FROM snapshot").fetchone()[0]
    result=audit(DB,stamp)
    provider=quote_coverage(DB.parent/"kotak-quote-coverage.csv")
    return {**result,"provider_audit":provider,"review":[*result["review"],*(provider["issues"] if provider else [])]}


@app.get("/api/market/corporate-actions")
def corporate_actions(isin: str=Query(pattern=r"^IN[A-Z0-9]{9}[0-9]$")):
    return calendar_snapshot(isin)


@app.get("/api/research/prospective-suppliers")
def prospective_supplier_status():
    """Return immutable prospective-validation counts and completed results."""
    from .prospective_suppliers import connect as supplier_connect, DB as supplier_db
    from .supplier_discovery import setup
    with supplier_connect(supplier_db) as db:
        setup(db)
        counts = {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                  for table in ("observations", "forecasts", "results")}
        discovery = {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                     for table in ("filing_discovery", "disruption_events", "event_forecasts")}
        results = [dict(row) for row in db.execute(
            "SELECT id,entry,exit,excess,outcome,brier FROM results ORDER BY exit DESC LIMIT 100")]
    return {"counts": counts, "discovery": discovery, "results": results}


@app.get("/api/research/rag-status")
def rag_status():
    """Expose local retrieval health without exposing document contents."""
    from .supplier_documents import status
    return status()


@app.post("/api/workbook/history")
def history(body: Allocation):
    """Fixed quantities implied by amounts at the common latest close."""
    with closing(connect(DB)) as db:
        db.execute("BEGIN")
        rows=eligible(db,body.holdings)
        end=json.loads(db.execute("SELECT coverage FROM snapshot").fetchone()[0])["end"]
        totals={}
        counts={}
        for isin, amount in body.holdings.items():
            row=rows[isin]
            for venue,active in [("NSE","Trading list" in row["nse_status"]),("BSE",row["bse_status"]=="Active")]:
                if not active:
                    continue
                prices=dict(db.execute("SELECT day,close FROM prices WHERE isin=? AND exchange=?",(isin,venue)))
                if prices.get(end):
                    break
            else:
                return {"points":[]}
            for day,price in prices.items():
                totals[day]=totals.get(day,0)+amount*price/prices[end]
                counts[day]=counts.get(day,0)+1
        return {"points":[dict(day=d,close=round(totals[d],2)) for d in sorted(totals)
                          if counts[d]==len(rows)]}


app.mount("/", StaticFiles(directory=ROOT/"frontend/web/dist",html=True,check_dir=False), name="web")
