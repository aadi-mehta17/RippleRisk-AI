"""Back up the local SQLite workspace without interrupting readers."""
from contextlib import closing
from datetime import date, datetime, timezone
import argparse
from pathlib import Path
import sqlite3
from .storage import DB


def backup(source: Path, destination: Path) -> Path:
    source = source.resolve(strict=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents replacing a backup, even if two jobs start together.
    with destination.open("xb"):
        pass
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original:
            with closing(sqlite3.connect(destination)) as copy:
                original.backup(copy)
                if copy.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise RuntimeError("The SQLite backup did not pass its integrity check")
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return destination


def weekly_backup(source: Path, folder: Path, today=None) -> Path:
    """Maintain two verified rolling weekly copies plus any manual snapshots."""
    today=today or date.today()
    week=(today.toordinal()-1)//7
    target=folder/f"weekly-{week%2}.sqlite3"
    if target.exists() and (date.fromtimestamp(target.stat().st_mtime).toordinal()-1)//7==week:
        return target
    tag=datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%fZ")
    staged=backup(source,folder/f"weekly-{tag}.tmp")
    try:
        staged.replace(target)
    finally:
        staged.unlink(missing_ok=True)
    return target


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weekly",action="store_true")
    args=parser.parse_args()
    folder=DB.parent/"backups"
    if args.weekly:
        print(weekly_backup(DB,folder))
    else:
        tag=datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%fZ")
        print(backup(DB,folder/f"ripple-{tag}.sqlite3"))
