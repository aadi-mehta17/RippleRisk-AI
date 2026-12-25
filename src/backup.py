"""Back up the local SQLite workspace without interrupting readers."""
from contextlib import closing
from datetime import datetime, timezone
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


if __name__ == "__main__":
    tag = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%fZ")
    print(backup(DB, DB.parent / "backups" / f"ripple-{tag}.sqlite3"))
