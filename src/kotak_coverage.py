"""Reconcile active exchange listings against Kotak's read-only market quotes."""
import csv
import os
from contextlib import closing
from pathlib import Path
from time import sleep

from .kotak_quotes import instrument_map, kotak_snapshot
from .storage import DB, connect


def audit_quotes(token, database=DB, destination=None):
    if not token:
        raise ValueError("Kotak Neo token is not configured")
    path = Path(destination or database.parent / "kotak-quote-coverage.csv")
    with closing(connect(database)) as db:
        listings = db.execute("SELECT isin,company,nse_status,bse_status FROM stocks WHERE eligible=1 ORDER BY isin").fetchall()
    rows = []
    for venue, segment in (("NSE", "nse_cm"), ("BSE", "bse_cm")):
        mapping = instrument_map(segment, token)
        selected = [r for r in listings if ("Trading list" in r["nse_status"] if venue == "NSE" else r["bse_status"] == "Active")]
        mapped = [r for r in selected if r["isin"] in mapping]
        for r in selected:
            if r["isin"] not in mapping:
                rows.append((venue, r["isin"], r["company"], "no provider instrument", "", ""))
        for start in range(0, len(mapped), 40):
            batch = mapped[start:start + 40]
            keys = tuple(f"{venue}_EQ|{r['isin']}" for r in batch)
            quotes = {item["key"]: item for item in kotak_snapshot(keys, token)}
            for r, key in zip(batch, keys):
                item = quotes.get(key)
                rows.append((venue, r["isin"], r["company"], "quote" if item else "no positive quote returned",
                             item["price"] if item else "", item["traded_at"] if item else ""))
            sleep(.25)
        print(venue, "checked", len(selected), "mapped", len(mapped), flush=True)
    path.parent.mkdir(exist_ok=True,parents=True)
    stage = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    with stage.open("w", encoding="utf-8-sig", newline="") as output:
        writer=csv.writer(output); writer.writerow(("venue","isin","company","status","price","last_update")); writer.writerows(rows)
    stage.replace(path)
    print("Completed quote coverage audit",len(rows),"listings",flush=True)


if __name__ == "__main__":
    audit_quotes(os.environ.get("RR_KOTAK_ACCESS_TOKEN", "").strip())
