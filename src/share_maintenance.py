"""Refresh an isolated public instance from committed public research files.

Never imports the source workspace's databases, provider settings or .local files.
Only tracked data/ and models/ entries from the expected GitHub repository are read.
"""
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
from threading import Event, Thread
import zipfile

import numpy as np
import pandas as pd

from .storage import ROOT, DB, FILES, initialize
from .backup import weekly_backup

REMOTE = "https://github.com/aadi-mehta17/RippleRisk-AI"
MARKER = "public-instance.json"
STATUS = "share-refresh.json"

class UpstreamSnapshotBehind(ValueError):
    """The public copy has newer official closes than the Git snapshot."""


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    staged = path.with_name(path.name + ".tmp")
    staged.write_text(json.dumps(value, indent=2), encoding="utf-8")
    staged.replace(path)


def read_status(root=ROOT):
    target = root / ".local" / STATUS
    try:
        state = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {"status": "not_checked", "last_success": None}
    return {"shared": (root / ".local" / MARKER).is_file(), **state}


def git(source, *args):
    # Provider settings are unnecessary for public Git reads.
    env = {k: v for k, v in os.environ.items() if not k.startswith("RR_")
           and k not in {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "RIPPLERISK_API_TOKEN"}}
    env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never")
    return subprocess.run(["git", "-C", str(source), *args], env=env,
                          cwd=source, check=True, capture_output=True, timeout=90).stdout


def allowed(name):
    path = PurePosixPath(name)
    return (not path.is_absolute() and len(path.parts) > 1
            and path.parts[0] in {"data", "models"}
            and not any(part in {"..", ".local", ".git"} or ":" in part
                        for part in path.parts))


def validate(stage):
    for name in FILES:
        if not (stage / "data" / name).is_file():
            raise ValueError("Incomplete committed market snapshot")
    coverage = json.loads((stage / "data/coverage.json").read_text())
    directory = pd.read_csv(stage / "data/directory.csv", dtype=str, keep_default_na=False)
    active = directory.Active.eq("True") & directory.Type.isin(["Company security", "Alternate equity"])
    if int(active.sum()) != coverage["active"]:
        raise ValueError("Market counts disagree")
    closes = pd.read_parquet(stage / "data/closes.parquet")
    prices = pd.to_numeric(closes.ClsPric, errors="coerce")
    if not len(closes) or not np.isfinite(prices).all() or prices.le(0).any():
        raise ValueError("Invalid closing prices")
    if closes.duplicated(["ISIN", "Exchange", "TradDt"]).any():
        raise ValueError("Duplicate closing prices")


def sync_public_files(source, root=ROOT, *, fetch=True, initialize_db=None):
    source, root = source.resolve(strict=True), root.resolve(strict=True)
    if source == root or not (root / ".local" / MARKER).is_file():
        raise ValueError("A distinct marked public instance is required")
    remote = git(source, "remote", "get-url", "origin").decode().strip().removesuffix(".git")
    if fetch and remote != REMOTE:
        raise ValueError("Unexpected source repository")
    ref = "origin/main" if fetch else "HEAD"
    if fetch:
        git(source, "fetch", "--no-tags", "origin", "main")
    commit = git(source, "rev-parse", ref).decode().strip()
    trees = git(source, "rev-parse", f"{ref}:data", f"{ref}:models").decode().splitlines()
    fingerprint = ":".join(trees)
    manifest_path = root / ".local/share-source.json"
    try:
        previous = json.loads(manifest_path.read_text())
    except (OSError, ValueError):
        previous = {}
    if previous.get("fingerprint") == fingerprint:
        return {"commit": commit, "changed_files": 0, "source_snapshot_changed": False}
    payload = git(source, "archive", "--format=zip", ref, "data", "models")
    # This directory is created and deleted only inside the isolated instance.
    with TemporaryDirectory(prefix="share-stage-", dir=root / ".local") as folder:
        stage = Path(folder).resolve()
        if stage.parent != (root / ".local").resolve():
            raise ValueError("Unexpected staging directory")
        entries = []
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            if sum(item.file_size for item in archive.infolist()) > 2_000_000_000:
                raise ValueError("Public archive is too large")
            for item in archive.infolist():
                if item.is_dir():
                    continue
                if not allowed(item.filename) or (item.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError("Unexpected public archive entry")
                target = stage / item.filename
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(item))
                entries.append(item.filename)
        validate(stage)
        old_coverage = root / "data/coverage.json"
        if old_coverage.exists():
            incoming = json.loads((stage / "data/coverage.json").read_text())
            old = json.loads(old_coverage.read_text())
            if incoming.get("active", 0) < old.get("active", 0) * .98:
                raise ValueError("Public directory regressed")
            for venue, end in old.get("venue_end", {}).items():
                if incoming.get("venue_end", {}).get(venue, "") < end:
                    raise UpstreamSnapshotBehind("Public market dates regressed")
        changed = []
        for name in entries:
            incoming, target = stage / name, root / name
            if target.exists() and hashlib.sha256(incoming.read_bytes()).digest() == hashlib.sha256(target.read_bytes()).digest():
                continue
            old = stage / "rollback" / name
            if target.exists():
                old.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, old)
            changed.append((name, old if target.exists() else None))
        try:
            for name, _ in changed:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                staged = target.with_name(target.name + ".share-update")
                shutil.copyfile(stage / name, staged)
                staged.replace(target)
            (initialize_db or initialize)(root / ".local/ripple.sqlite3")
        except BaseException:
            for name, old in changed:
                target = root / name
                if old:
                    shutil.copy2(old, target)
                else:
                    target.unlink(missing_ok=True)
            raise
    write_json(manifest_path, {"fingerprint": fingerprint, "commit": commit})
    return {"commit": commit, "changed_files": len(changed), "source_snapshot_changed": True}


def backup_public(root=ROOT):
    checked = 0
    for source in (root / ".local").glob("*.sqlite3"):
        copy = weekly_backup(source, root / ".local/backups" / source.stem)
        with closing(sqlite3.connect(copy.as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                raise RuntimeError("Public backup integrity check failed")
        checked += 1
    return checked


def run_cycle(source, root=ROOT):
    from .refresh import market_lock
    try:
        with market_lock(root / ".local/share-refresh.lock"):
            return _run_cycle(source, root)
    except RuntimeError as error:
        if str(error) == "Another RippleRisk market refresh holds the lock.":
            return read_status(root)
        raise


def _run_cycle(source, root=ROOT):
    state = read_status(root)
    previous_steps = state.get("steps", {}).copy()
    state.update(status="running", checked_at=now(), steps={}, saved_prices_changed=False,
                 source_snapshot_changed=False, price_refresh_status="not_checked")
    write_json(root / ".local" / STATUS, state)
    try:
        state["backups_checked"] = backup_public(root)
    except Exception as error:
        state.update(status="failed", error_type=type(error).__name__)
        state['steps']['backups']='failed'
        write_json(root / ".local" / STATUS, state)
        return state
    try:
        state.update(sync_public_files(source, root))
        state["source_sync"] = "ok"
        state["steps"]["market"] = "ok"
    except UpstreamSnapshotBehind:
        state.update(source_sync="upstream_behind_local_closes",changed_files=0)
        state["steps"]["market"] = "ok"
    except Exception as error:
        # GitHub availability must not block a permitted exchange archive check.
        # Retain all local files and report the Git failure separately.
        state.update(source_sync="unavailable_local_files_retained",changed_files=0,error_type=type(error).__name__)
        state['steps']['market']='failed_previous_data_retained'
    jobs = [("saved_prices", ["-m", "src.saved_price_refresh"]),
            ("prospective", ["-m", "src.prospective_suppliers"]),
            ("rag", ["scripts/index_supplier_documents.py"])]
    from .account_delivery import mail_config
    if mail_config() is not None:
        jobs.append(("email_alerts", ["-m", "src.email_alerts", "--send"]))
    for name, args in jobs:
        if name != "saved_prices" and not state['saved_prices_changed'] and not state['source_snapshot_changed'] and state.get("changed_files") == 0 and state.get("last_success") and previous_steps.get(name) == "ok":
            state["steps"][name] = "ok"
            continue
        try:
            import sys
            result = subprocess.run([sys.executable, *args], cwd=root, capture_output=True, timeout=180)
            state["steps"][name] = "ok" if result.returncode == 0 else "failed_previous_data_retained"
            if name == "saved_prices" and result.returncode != 0:
                state['price_refresh_status'] = state['steps'][name]
            if name == "saved_prices" and result.returncode == 0:
                prices = json.loads((root / '.local/saved-price-refresh.json').read_text(encoding='utf-8'))
                previous_dates = state.get('price_dates')
                state['price_dates'] = prices['venue_end']
                state['price_refresh_status'] = prices['status']
                state['saved_prices_changed'] = bool(prices['changed'] or previous_dates != prices['venue_end'])
                if prices['status'] != 'current':
                    state['steps'][name] = prices['status']
        except (OSError, ValueError, subprocess.TimeoutExpired):
            state["steps"][name] = "failed_previous_data_retained"
            if name == "saved_prices":
                state['price_refresh_status'] = state['steps'][name]
    # Back up ledgers created on the first successful discovery run as well.
    try:
        state["backups_checked"] = backup_public(root)
    except Exception:
        state["steps"]["backups"] = "failed"
    status="failed" if state['steps'].get('market')=='failed_previous_data_retained' else "ok" if all(v == "ok" for v in state["steps"].values()) else "partial"
    state.update(status=status,completed_at=now())
    if status=='ok':
        state['last_success']=state['completed_at']
        state.pop("error_type", None)
    write_json(root / ".local" / STATUS, state)
    return state


class PublicWorker:
    def __init__(self):
        self.stop = Event()
        self.thread = None

    def start(self):
        source = os.getenv("RR_PUBLIC_SOURCE_ROOT", "")
        if os.getenv("RR_PUBLIC_SHARE") != "1" or not source or not (ROOT / ".local" / MARKER).is_file():
            return
        def loop():
            while not self.stop.is_set():
                try:
                    run_cycle(Path(source))
                except Exception as error:
                    write_json(ROOT / ".local" / STATUS, {"status": "failed", "checked_at": now(), "error_type": type(error).__name__})
                if self.stop.wait(900):
                    break
        self.thread = Thread(target=loop, name="public-market-refresh", daemon=True)
        self.thread.start()

    def close(self):
        self.stop.set()


if __name__ == "__main__":
    source = os.environ.get("RR_PUBLIC_SOURCE_ROOT", "")
    if not source:
        raise SystemExit("Set the public Git source path first")
    print(json.dumps(run_cycle(Path(source))))
