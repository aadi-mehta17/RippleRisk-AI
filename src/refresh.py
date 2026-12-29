"""Refresh locally with validation and a staged replacement. No holdings are sent."""
import json
import tempfile, shutil
from contextlib import contextmanager
from datetime import date
from pathlib import Path
import os
import pandas as pd
import requests
from . import sources, market, directory, coverage
from .daily import DATA, HEADERS, fetch

OUTPUTS=("closes.parquet","gaps.csv","unmatched_trades.csv","coverage.json","directory.csv")


def guard(stats, prior):
    if set(stats["sessions"]) != {"BSE","NSE"} or min(stats["sessions"].values())<21:
        raise ValueError("Both exchanges need at least 21 sessions for screening")
    if stats["active"]<5000 or stats["classified"]<.95*stats["active"]:
        raise ValueError("Unexpected listing or classification shortfall")
    if prior:
        for venue, count in prior["sessions"].items():
            if stats["sessions"][venue]<count:
                raise ValueError("Fewer sessions on "+venue)
            if stats["venue_end"][venue]<prior.get("venue_end",{}).get(venue,""):
                raise ValueError("Last trade date regressed on "+venue)
        if stats["end"]<prior["end"] or stats["active"]<prior["active"]*.98:
            raise ValueError("Data regressed. Review exchange files.")


def publish(d, folder):
    coverage.save(d,folder)
    stats=json.loads((folder/"coverage.json").read_text())
    old=DATA/"coverage.json"
    guard(stats,json.loads(old.read_text()) if old.exists() else None)
    # Restore all replaced files if Windows locks a destination mid-refresh.
    backup=folder/"previous"
    backup.mkdir(exist_ok=True)
    changed=[]
    try:
        for name in OUTPUTS:
            shutil.copy2(DATA/name,backup/name)
            (folder/name).replace(DATA/name)
            changed.append(name)
    except OSError:
        for name in reversed(changed):
            (backup/name).replace(DATA/name)
        raise


def _refresh(fetch_prices=True):
    # Bootstrap the private cache for a fresh local checkout.
    for name in ("susp0.xlsx","susp1.xlsx","master.csv"):
        file=DATA/"raw"/name
        if not file.exists():
            r=requests.get(sources.urls[name],headers=HEADERS,timeout=30)
            r.raise_for_status()
            if len(r.content)<5000 or r.content.lstrip().startswith(b"<"):
                raise ValueError("Invalid reference download")
            file.write_bytes(r.content)
    last=json.loads((DATA/"coverage.json").read_text())["end"]
    if fetch_prices:
        fetch(max(10,(date.today()-date.fromisoformat(last)).days+2))
    with tempfile.TemporaryDirectory(dir=DATA) as td:
        folder=Path(td)
        raw=folder/"raw"
        raw.mkdir()
        cached=[]
        with requests.Session() as client:
            for key in ("nse.csv","sme.csv","Active.json","Suspended.json","total.csv","emerge.csv"):
                try:
                    r=client.get(sources.urls[key],headers=HEADERS,timeout=30)
                    r.raise_for_status()
                    if len(r.content)<5000 or r.content.lstrip().startswith(b"<"):
                        raise ValueError("Unexpected file "+key)
                    (raw/key).write_bytes(r.content)
                except (requests.RequestException,ValueError):
                    cached.append(key)
                    shutil.copy2(DATA/"raw"/key,raw/key)
        for f in ("susp0.xlsx","susp1.xlsx"):
            (raw/f).write_bytes((DATA/"raw"/f).read_bytes())
        try:
            market.collect(raw/"market.csv")
        except (requests.RequestException,ValueError,KeyError):
            cached.append("market.csv")
            shutil.copy2(DATA/"raw/market.csv",raw/"market.csv")
        d=coverage.classify(directory.build(raw),raw)
        d["CachedSources"]=", ".join(cached)
        print("Using cached copies",cached)
        publish(d,folder)
        for f in list(raw.iterdir()):
            f.replace(DATA/"raw"/f)
        from .storage import DB, initialize
        if DB.exists():
            initialize()
        from .announcements import collect
        collect()


@contextmanager
def market_lock(lock=None):
    lock = Path(lock) if lock is not None else DATA.parent / ".local" / "market-refresh.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+b") as handle:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (BlockingIOError, PermissionError, OSError) as error:
            raise RuntimeError("Another RippleRisk market refresh holds the lock.") from error
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def refresh(fetch_prices=True):
    with market_lock():
        _refresh(fetch_prices)


if __name__=="__main__":
    refresh()

