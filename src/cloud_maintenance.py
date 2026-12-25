"""GitHub-hosted public maintenance; preserve the last verified snapshot on source outages."""
import argparse
from datetime import date
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import pandas as pd
import requests

from .announcements import collect as collect_announcements
from .bse_sectors import collect as collect_sectors
from .calendar_refresh import refresh as refresh_calendar
from .corporate_actions import PUBLIC_OUTPUT
from .daily import DAILY, fetch, retry_paired_gaps
from .maintenance_sync import publish_status, sync
from .refresh import market_lock, publish, refresh
from .storage import DATA, DB, ROOT, initialize


def apply_verified_bse(directory, reviews):
    if not reviews.exists():
        return 0
    records=pd.read_csv(reviews,dtype=str,keep_default_na=False).set_index(["ISIN","BSE"],verify_integrity=True)
    changed=0
    for index,row in directory[directory.SectorSource.str.contains("provisional")].iterrows():
        key=(row.ISIN,row.BSE)
        if key in records.index:
            evidence=records.loc[key]
            if evidence.Evidence.startswith("https://api.bseindia.com/") and evidence.Sector:
                directory.loc[index,["Sector","Industry","SectorSource","Evidence"]]=[evidence.Sector,evidence.Industry,"BSE · ISIN",evidence.Evidence]
                changed+=1
    return changed


def run(weekly=False):
    DB.parent.mkdir(parents=True,exist_ok=True)
    previous=json.loads((DATA/"coverage.json").read_text())
    previous_status_path=ROOT/"documentation/maintenance-status.json"
    prior=json.loads(previous_status_path.read_text()) if previous_status_path.is_file() else {}
    before={path.name for path in DAILY.glob("*.csv.gz")}
    review_status=ROOT/"documentation/bse-sector-attempts.json"
    if weekly:
        retry_paired_gaps()
        try:
            collect_sectors(limit=10,attempts_path=review_status)
        except (ValueError,OSError,requests.RequestException):
            print("Public sector review deferred",flush=True)
        refresh_calendar(PUBLIC_OUTPUT,DB.parent/"cloud-calendar-imports")
    days=max(10,min(45,(date.today()-date.fromisoformat(previous["end"])).days+2))
    fetch(days)
    new_files={path.name for path in DAILY.glob("*.csv.gz")}-before
    try:
        refresh(fetch_prices=False)
        reference_status="reference refresh completed; inspect cached-source labels"
    except (requests.RequestException,ValueError,RuntimeError,OSError,KeyError):
        reference_status="reference source unavailable; previous directory retained"
        with market_lock():
            directory=pd.read_csv(DATA/"directory.csv",dtype=str,keep_default_na=False)
            reviewed=apply_verified_bse(directory,DATA/"bse_sector_review.csv")
            if new_files or reviewed:
                with TemporaryDirectory(dir=DATA) as folder:
                    publish(directory,Path(folder))
        collect_announcements()
    initialize()
    if review_status.is_file():
        shutil.copy2(review_status,DB.parent/"bse-sector-attempts.json")
    frozen=prior.get("frozen_model",{}).get("result")
    if frozen and not (DB.parent/"frozen-model-review.json").exists():
        (DB.parent/"frozen-model-review.json").write_text(json.dumps(frozen),encoding="utf-8")
    evaluation=subprocess.run([sys.executable,"-m","checks.frozen_review","--refresh-adjusted"],check=False).returncode
    cloud_status={"reference_status":reference_status,"new_archive_files":len(new_files),
                  "weekly_checks_attempted":weekly,"frozen_evaluation_check_exit":evaluation}
    with market_lock():
        report=publish_status(cloud=cloud_status)
        print("Cloud maintenance verified",report["exchange_snapshot"],flush=True)
        print(sync(),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weekly",action="store_true")
    run(parser.parse_args().weekly or date.today().weekday()==0)
