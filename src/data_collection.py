from pathlib import Path
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
SYMBOLS = "MARUTI M&M BAJAJ-AUTO HEROMOTOCO EICHERMOT TVSMOTOR BOSCHLTD MOTHERSON BHARATFORG APOLLOTYRE".split()
PRICES = ROOT / "data/stock_prices.csv"


def collect():
    yf.set_tz_cache_location(str(ROOT / ".cache"))
    names = [s + ".NS" for s in SYMBOLS] + ["^CNXAUTO"]
    frame = yf.download(names, start="2019-01-01", end="2025-01-01",
                        auto_adjust=False, threads=False, progress=False)["Adj Close"]
    frame = frame.reindex(columns=names).sort_index()
    print(frame.count())
    if frame.count().min() < 1400 or frame.index.has_duplicates:
        raise ValueError("Incomplete price history. Existing CSV preserved.")
    frame.columns = SYMBOLS + ["NIFTY_AUTO"]
    frame.to_csv(PRICES, index_label="Date")


if __name__ == "__main__":
    collect()
