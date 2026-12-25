"""Verify uncertain equity sector labels against BSE's official quote headers."""
import csv
import argparse
import json
from datetime import date
from pathlib import Path
from time import sleep

import pandas as pd
import requests

from .daily import DATA, HEADERS

URL = "https://api.bseindia.com/BseIndiaAPI/api/ComHeadernew/w"
FIELDS = ("ISIN", "BSE", "Sector", "Industry", "Evidence", "Reviewed")


def verified_record(payload, isin, code, evidence):
    if not isinstance(payload, dict) or str(payload.get("SecurityCode", "")) != code or payload.get("ISIN") != isin:
        return None
    sector = str(payload.get("Sector") or "").strip()
    industry = str(payload.get("Industry") or "").strip()
    if sector.casefold() in {"", "-", "na", "n/a", "not applicable", "unclassified", "others"}:
        return None
    return dict(ISIN=isin, BSE=code, Sector=sector, Industry=industry, Evidence=evidence, Reviewed=date.today().isoformat())


def save(records, target):
    stage=target.with_suffix(".tmp")
    with stage.open("w", encoding="utf-8", newline="") as file:
        writer=csv.DictWriter(file,fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records.values())
    stage.replace(target)


def collect(directory=DATA/"directory.csv", target=DATA/"bse_sector_review.csv", limit=None, attempts_path=None):
    stocks = pd.read_csv(directory, dtype=str, keep_default_na=False)
    selected = stocks[stocks.Active.eq("True") & stocks.Type.isin(["Company security", "Alternate equity"])
                      & stocks.SectorSource.str.contains("provisional") & stocks.BSE.str.fullmatch(r"\d{6}")]
    records = {}
    if target.is_file():
        with target.open(encoding="utf-8-sig", newline="") as file:
            records = {(r["ISIN"], r["BSE"]): r for r in csv.DictReader(file)}
    attempts_path=attempts_path or DATA.parent/".local/bse-sector-attempts.json"
    attempts=json.loads(attempts_path.read_text(encoding="utf-8")) if attempts_path.is_file() else {}
    selected=selected.assign(_last_attempt=selected.ISIN.map(lambda isin: attempts.get(isin,"")))
    selected=selected.sort_values(["_last_attempt","ISIN"])
    added = attempted = 0
    with requests.Session() as client:
        for row in selected.itertuples():
            key = row.ISIN, row.BSE
            if key in records:
                continue
            if limit is not None and attempted>=limit:
                break
            attempted+=1
            attempts[row.ISIN]=date.today().isoformat()
            try:
                response = client.get(URL, params={"quotetype":"EQ", "scripcode":row.BSE, "seriesid":""}, headers=HEADERS, timeout=15)
                if response.status_code in (403, 429):
                    print("BSE returned", response.status_code, "stopping sector verification", flush=True)
                    break
                response.raise_for_status()
                result = verified_record(response.json(), row.ISIN, row.BSE, response.url)
                if result:
                    records[key] = result
                    added += 1
                    if added % 25 == 0:
                        save(records,target)
                        print("Verified", added, "new sector records", flush=True)
                else:
                    print("Unverified", row.ISIN, row.Company, flush=True)
            except (requests.RequestException, ValueError) as error:
                print("Unavailable", row.ISIN, type(error).__name__, flush=True)
            finally:
                sleep(.45)
    save(records,target)
    attempts_path.parent.mkdir(parents=True,exist_ok=True)
    stage=attempts_path.with_suffix(".tmp")
    stage.write_text(json.dumps(attempts,indent=2),encoding="utf-8")
    stage.replace(attempts_path)
    print("Verified BSE sector records", added, "of", attempted, "attempted;", len(selected), "eligible provisional listings", flush=True)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit",type=int,default=20)
    args=parser.parse_args()
    if not 1<=args.limit<=200:
        parser.error("limit must be between 1 and 200")
    collect(limit=args.limit)
