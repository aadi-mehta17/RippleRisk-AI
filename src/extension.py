"""Collect an independent extension anchored to the last original close."""
from .storage import DATA,FILES,ROOT
from .data_collection import SYMBOLS
import numpy as np
import pandas as pd
import yfinance as yf


def original():
    frames=[pd.read_csv(DATA/f,index_col="Date",parse_dates=True) for f in FILES[3:]]
    frames[0]=frames[0][SYMBOLS]
    return pd.concat(frames,axis=1,verify_integrity=True).copy()


if __name__=="__main__":
    yf.set_tz_cache_location(str(ROOT/".cache"))
    stocks=original().columns.tolist()
    blocks=[]
    for i in range(0,len(stocks),12):
        names=[s+".NS" for s in stocks[i:i+12]]
        block=yf.download(names,start="2025-12-31",end="2026-12-23",auto_adjust=False,
                          threads=3,progress=False,timeout=12)["Adj Close"]
        block.columns=block.columns.str.removesuffix(".NS")
        blocks.append(block)
        print(i,flush=True)
    full=pd.concat(blocks,axis=1).reindex(columns=stocks).sort_index()
    if full.count().min()<200 or full.index.has_duplicates or (full<=0).any().any():
        full.to_csv(ROOT/".local/partial_prices.csv")
        raise ValueError("Inspect partial histories before using the extension")
    full.to_csv(DATA/"extension.csv",index_label="Date")
    print(full.shape,full.isna().sum().sum())
