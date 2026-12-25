"""Download the extended study separately to preserve the original baseline."""
import numpy as np
from .data_collection import ROOT, SYMBOLS, yf

STUDY = ROOT / "data/study_prices.csv"


def validate(frame):
    if list(frame.columns) != SYMBOLS + ["NIFTY_AUTO"]:
        raise ValueError("Unexpected symbols")
    dates = frame.index
    if dates.hasnans or dates.has_duplicates or not dates.is_monotonic_increasing:
        raise ValueError("Invalid dates")
    if not np.isfinite(frame.drop(columns="NIFTY_AUTO")).all().all():
        raise ValueError("Missing stock close")
    if (frame <= 0).any().any() or np.isinf(frame).any().any():
        raise ValueError("Invalid price")
    counts = frame.groupby(dates.year).count()
    if list(counts.index) != list(range(2019, 2026)) or counts.min().min() < 225:
        raise ValueError("Insufficient yearly coverage")


if __name__ == "__main__":
    yf.set_tz_cache_location(str(ROOT / ".cache"))
    names = [s + ".NS" for s in SYMBOLS] + ["^CNXAUTO"]
    frame = yf.download(names, start="2019-01-01", end="2026-01-01",
                        auto_adjust=False, threads=False, progress=False)["Adj Close"]
    frame = frame[names].sort_index()
    frame.columns = SYMBOLS + ["NIFTY_AUTO"]
    validate(frame)
    print(frame.count())
    temporary = STUDY.with_suffix(".tmp")
    frame.to_csv(temporary, index_label="Date")
    temporary.replace(STUDY)
