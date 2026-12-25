"""Publish validated maintenance results and synchronize only generated dataset files."""
import argparse
from contextlib import closing
from datetime import date
import json
import os
from pathlib import Path
import re
import subprocess
import csv
import gzip

from .corporate_actions import calendar_snapshot
from .market_quality import audit, quote_coverage
from .refresh import market_lock
from .storage import DB, ROOT, connect, version

REMOTE="https://github.com/aadi-mehta17/RippleRisk-AI.git"
COMMIT_PREFIX="chore(data): automated maintenance"
GENERATED={"data/closes.parquet","data/directory.csv","data/coverage.json","data/gaps.csv",
           "data/unmatched_trades.csv","data/bse_sector_review.csv","data/announcements_NSE.parquet",
           "data/announcements_BSE.parquet","data/corporate_actions_public.json","documentation/bse-sector-attempts.json",
           "documentation/maintenance-status.json",
           "documentation/quote-coverage-summary.json","documentation/broker-audit-cloud-status.json"}


def allowed(path):
    return path in GENERATED or bool(re.fullmatch(r"data/daily/\d{4}-\d{2}-\d{2}-(?:NSE|BSE)\.csv\.gz",path))


def write_json(path, value):
    content=json.dumps(value,indent=2,allow_nan=False)+"\n"
    if path.is_file() and path.read_text(encoding="utf-8")==content:
        return
    stage=path.with_suffix(".tmp");stage.write_text(content,encoding="utf-8");stage.replace(path)


def publish_status(cloud=None):
    status_path=ROOT/"documentation/maintenance-status.json"
    prior=json.loads(status_path.read_text(encoding="utf-8")) if status_path.is_file() else {}
    with closing(connect(DB)) as db:
        stamp,raw=db.execute("SELECT version,coverage FROM snapshot").fetchone()
        if stamp!=version():
            raise ValueError("Database and exchange snapshot disagree")
        coverage=json.loads(raw)
        model=json.loads((ROOT/"models/multi_sector.json").read_text())
        sessions=db.execute("SELECT count(DISTINCT day) FROM prices WHERE exchange='NSE' AND day>?",(model["as_of"],)).fetchone()[0]
    quality=audit(DB,stamp)
    if quality["invalid_prices"] or quality["duplicate_quote_keys"] or quality["active"]!=coverage["active"]:
        raise ValueError("Market snapshot failed integrity verification")
    provider=quote_coverage(DB.parent/"kotak-quote-coverage.csv")
    quotes=provider["venues"] if provider else None
    summary_path=ROOT/"documentation/quote-coverage-summary.json"
    published=json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.is_file() else None
    latest=lambda venues:max((row.get("latest_quote_date") or "" for row in (venues or {}).values()),default="")
    if published and (not quotes or latest(published)>latest(quotes)):
        quotes=published
        provider=None
    result_path=DB.parent/"frozen-model-review.json"
    result=json.loads(result_path.read_text()) if result_path.is_file() else prior.get("frozen_model",{}).get("result")
    if not result or result.get("score_as_of")!=model["as_of"] or sessions<20:
        result=None
    calendar_path=DB.parent/"calendar-refresh-status.json"
    calendar_checks=json.loads(calendar_path.read_text(encoding="utf-8")) if calendar_path.is_file() else None
    sector_path=DB.parent/"bse-sector-attempts.json"
    sector_checks=json.loads(sector_path.read_text(encoding="utf-8")) if sector_path.is_file() else {}
    ranges=calendar_snapshot("")["recorded_ranges"]
    report={"checked_on":date.today().isoformat(),"exchange_snapshot":coverage["snapshot"],
            "archive_start":coverage["start"],"venue_end":coverage["venue_end"],"sessions":coverage["sessions"],
            "active_equities":quality["active"],"provisional_sectors":quality["provisional_count"],
            "missing_historical_equities":quality["missing_history_count"],"invalid_prices":quality["invalid_prices"],
            "duplicate_quote_keys":quality["duplicate_quote_keys"],"broker_coverage":quotes,
            "broker_coverage_source":"local broker audit" if provider else "published aggregate" if quotes else "unavailable",
            "corporate_action_recorded_ranges":ranges or prior.get("corporate_action_recorded_ranges",{}),"calendar_checks":calendar_checks or prior.get("calendar_checks"),
            "sector_review_check":{"last_attempt":max(sector_checks.values(),default=None),"identifiers_attempted":len(sector_checks)},
            "frozen_model":{"as_of":model["as_of"],"available_sessions":sessions,"required_sessions":20,"result":result}}
    if cloud is not None:
        report["cloud_maintenance"]=cloud
        report["cloud_calendar_recorded_ranges"]=ranges
        report["corporate_action_recorded_ranges"]=prior.get("corporate_action_recorded_ranges") or ranges
    elif prior.get("cloud_maintenance"):
        report["cloud_maintenance"]=prior["cloud_maintenance"]
        report["cloud_calendar_recorded_ranges"]=prior.get("cloud_calendar_recorded_ranges",{})
    write_json(status_path,report)
    if quotes:
        write_json(ROOT/"documentation/quote-coverage-summary.json",quotes)
    return report


def git(root,*args):
    env={name:value for name,value in os.environ.items() if not name.startswith("RR_")
         and name not in {"RIPPLERISK_API_TOKEN","GIT_DIR","GIT_WORK_TREE","GIT_INDEX_FILE"}}
    env.update(GIT_TERMINAL_PROMPT="0",GCM_INTERACTIVE="Never")
    result=subprocess.run(["git","-C",str(root),*args],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          text=True,encoding="utf-8",errors="replace",timeout=120)
    if result.returncode:
        raise RuntimeError(f"Git {args[0]} failed ({result.returncode}); review repository state")
    return result.stdout


def names(output):
    return {path for path in output.split("\0") if path}


def authorized_repository(root,expected_remote):
    remote=git(root,"remote","get-url","--push","origin").strip()
    return git(root,"branch","--show-current").strip()=="main" and remote.rstrip("/").removesuffix(".git")==expected_remote.rstrip("/").removesuffix(".git")


def pull_cloud(root=ROOT,expected_remote=REMOTE):
    """Fast-forward only clean checkouts containing exclusively generated cloud updates."""
    if not authorized_repository(root,expected_remote):
        return "Cloud pull deferred: unexpected repository or branch"
    if git(root,"status","--porcelain").strip():
        return "Cloud pull deferred: working changes are present"
    git(root,"fetch","--no-tags","origin","main")
    ahead,behind=map(int,git(root,"rev-list","--left-right","--count","HEAD...origin/main").split())
    if ahead or not behind:
        return "Cloud pull deferred: local commits are pending" if ahead else "Cloud data already current"
    subjects=git(root,"log","--format=%s","HEAD..origin/main").splitlines()
    paths=names(git(root,"diff","--name-only","-z","HEAD","origin/main"))
    if any(not subject.startswith(COMMIT_PREFIX) for subject in subjects) or any(not allowed(path) for path in paths):
        return "Cloud pull deferred: collaborator source changes need review"
    git(root,"merge","--ff-only","origin/main")
    return "Cloud data fast-forwarded"


def validate_daily_file(root,path):
    if not path.startswith("data/daily/"):
        return True
    filename=Path(path).name
    day,venue=filename[:-7].rsplit("-",1)
    try:
        date.fromisoformat(day)
        with gzip.open(root/path,"rt",encoding="utf-8",newline="") as file:
            reader=csv.DictReader(file)
            required={"TradDt","ISIN","TckrSymb","SctySrs","FinInstrmId","ClsPric","TtlTradgVol","Exchange"}
            if set(reader.fieldnames or [])!=required:
                return False
            count=0
            for row in reader:
                if row["TradDt"]!=day or row["Exchange"]!=venue or None in row:
                    return False
                count+=1
        return count>=100
    except (OSError,ValueError,TypeError,KeyError,csv.Error):
        return False


def sync(root=ROOT,expected_remote=REMOTE):
    if not authorized_repository(root,expected_remote):
        return "Git synchronization deferred: unexpected branch or remote"
    if names(git(root,"diff","--cached","--name-only","-z")):
        return "Git synchronization deferred: a staged change needs review"
    changed=names(git(root,"diff","--name-only","-z"))|names(git(root,"ls-files","--others","--exclude-standard","-z"))
    if any(not allowed(path) for path in changed):
        return "Git synchronization deferred: unrelated working changes are present"
    if any(not (root/path).is_file() for path in changed):
        return "Git synchronization deferred: generated files are missing"
    if any(not validate_daily_file(root,path) for path in changed):
        return "Git synchronization deferred: an archive file failed validation"
    git(root,"fetch","--no-tags","origin","main")
    ahead,behind=map(int,git(root,"rev-list","--left-right","--count","HEAD...origin/main").split())
    if behind:
        return "Git synchronization deferred: collaborators updated main"
    if ahead:
        subjects=git(root,"log","--format=%s","origin/main..HEAD").splitlines()
        pending=names(git(root,"diff","--name-only","-z","origin/main","HEAD"))
        if any(not subject.startswith(COMMIT_PREFIX) for subject in subjects) or any(not allowed(p) for p in pending):
            return "Git synchronization deferred: unpublished user commits are present"
    if changed:
        paths=sorted(changed)
        git(root,"add","--",*paths)
        staged=names(git(root,"diff","--cached","--name-only","-z"))
        if not staged.issubset(changed):
            return "Git synchronization deferred: staged changes changed concurrently"
        if staged:
            git(root,"commit","-m",f"{COMMIT_PREFIX} {date.today().isoformat()}","--",*sorted(staged))
    if changed or ahead:
        git(root,"push","origin","HEAD:main")
    return "GitHub maintenance synchronization complete"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish-only",action="store_true")
    parser.add_argument("--pull-cloud",action="store_true")
    args=parser.parse_args()
    with market_lock():
        if args.pull_cloud:
            outcome=pull_cloud()
            print(outcome,flush=True)
            if outcome=="Cloud data fast-forwarded":
                from .storage import initialize
                initialize()
            return
        report=publish_status()
        print("Verified maintenance status",report["exchange_snapshot"],flush=True)
        if not args.publish_only and (DB.parent/"auto-github-sync.enabled").is_file():
            print(sync(),flush=True)


if __name__=="__main__":
    main()
