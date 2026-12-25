import pandas as pd
import numpy as np
from .study_data import STUDY, ROOT, yf
from .extended import FILE
from .data_collection import SYMBOLS
DATA=ROOT/"data"
if __name__=="__main__":
    yf.set_tz_cache_location(str(ROOT/".cache"))
    dates=pd.read_csv(STUDY,index_col=0,parse_dates=True).index
    known=set(SYMBOLS)|set(pd.read_csv(FILE,nrows=0).columns)
    companies=pd.read_csv(DATA/"raw/total.csv")
    symbols=companies[~companies.Symbol.isin(known)].groupby("Industry").head(12).Symbol.tolist()
    frames=[]
    for i in range(0,len(symbols),12):
        ids=[s+".NS" for s in symbols[i:i+12]]
        try:
            df=yf.download(ids,start="2019-01-01",end="2026-01-01",threads=4,progress=False,auto_adjust=False,timeout=10)["Adj Close"].reindex(dates)
            df.columns=df.columns.str.removesuffix(".NS")
            frames.append(df.where(np.isfinite(df)&(df>0)).dropna(axis=1))
            combined=pd.concat(frames,axis=1)
            print(i,len(combined.columns),flush=True)
            if len(combined.columns)>=72:combined.to_csv(DATA/"expanded.csv",index_label="Date")
        except Exception as e:print(e)

