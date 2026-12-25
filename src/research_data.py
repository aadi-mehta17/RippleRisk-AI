from .data_collection import ROOT, SYMBOLS
import yfinance as yf
import pandas as pd

if __name__ == "__main__":
    yf.set_tz_cache_location(str(ROOT/".cache"))
    names=[s+".NS" for s in SYMBOLS]+["^CNXAUTO"]
    df=yf.download(names,start="2019-01-01",end="2026-12-23",auto_adjust=False,
                   threads=False,progress=False)["Adj Close"][names].sort_index()
    df.columns=SYMBOLS+["NIFTY_AUTO"]
    print(df.groupby(df.index.year).count().min(axis=1))
    if df.loc["2026"].count().min()<200 or df.index.has_duplicates:
        raise ValueError("Incomplete 2026 coverage")
    df.to_csv(ROOT/"data/research_2026.csv",index_label="Date")
