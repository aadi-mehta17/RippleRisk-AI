"""Read-only reconciliation of saved directory records and published close data."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
import csv
import json

from .storage import connect


def quote_coverage(path: Path):
    if not path.is_file():
        return None
    counts = {}
    identities = set()
    quote_dates = {}
    issues = []
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            venue = row["venue"]
            key = (venue, row["isin"])
            if venue not in ("NSE", "BSE") or key in identities:
                raise ValueError("Invalid quote coverage audit")
            identities.add(key)
            totals = counts.setdefault(venue, {"checked": 0, "quotes": 0, "unmapped": 0, "no_price": 0, "failed": 0})
            totals["checked"] += 1
            column = {"quote":"quotes", "no provider instrument":"unmapped", "no positive quote returned":"no_price", "request failed":"failed"}[row["status"]]
            totals[column] += 1
            if column != "quotes":
                issues.append({"isin":row["isin"],"company":row["company"],"reason":f"{venue} · Kotak Neo: {row['status']}"})
                continue
            try:
                stamp = datetime.fromisoformat(row["last_update"])
                day = stamp.astimezone(timezone(timedelta(hours=5,minutes=30))).date().isoformat() if stamp.tzinfo else None
            except ValueError:
                day = None
            quote_dates.setdefault(venue,[]).append(day)
    for venue, totals in counts.items():
        dates=quote_dates.get(venue,[])
        latest=max((day for day in dates if day),default=None)
        totals.update(latest_quote_date=latest,latest_date_quotes=dates.count(latest) if latest else 0,
                      undated_quotes=dates.count(None))
    return {"venues":counts,"file_modified":path.stat().st_mtime,"issues":issues}


@lru_cache(maxsize=4)
def audit(path, snapshot_version):
    with closing(connect(path)) as db:
        db.execute("BEGIN")
        stats=json.loads(db.execute("SELECT coverage FROM snapshot").fetchone()[0])
        rows=db.execute("""SELECT id,isin,company,sector_source,last_trade,nse_status,bse_status
                          FROM stocks WHERE eligible=1 ORDER BY company COLLATE NOCASE,id""").fetchall()
        gaps=[{"isin":r["isin"],"company":r["company"],"reason":"No matched trade"} for r in rows
              if not r["last_trade"]]
        provisional=[{"isin":r["isin"],"company":r["company"],"reason":r["sector_source"]} for r in rows
                     if "provisional" in r["sector_source"]]
        counts={}
        for venue in ("NSE","BSE"):
            day=stats["venue_end"][venue]
            clause="s.nse_status LIKE '%Trading list%'" if venue=="NSE" else "s.bse_status='Active'"
            listed,traded=db.execute(f"""SELECT count(*),count(p.isin) FROM stocks s
                LEFT JOIN prices p ON p.isin=s.isin AND p.exchange=? AND p.day=?
                WHERE s.eligible=1 AND {clause}""",(venue,day)).fetchone()
            counts[venue]={"as_of":day,"listed":listed,"traded":traded,"no_close":listed-traded}
        invalid=db.execute("""SELECT count(*) FROM prices WHERE close IS NULL OR close<=0 OR close>=1e10
                            OR volume IS NULL OR volume<=0""").fetchone()[0]
        duplicate=db.execute("""SELECT count(*) FROM (
                        SELECT isin,exchange,day FROM prices
                        GROUP BY isin,exchange,day HAVING count(*)>1)""").fetchone()[0]
    return {"snapshot":stats["snapshot"],"active":len(rows),"venues":counts,
            "invalid_prices":invalid,"duplicate_quote_keys":duplicate,
            "provisional_count":len(provisional),"missing_history_count":len(gaps),
            "review":gaps+provisional}
