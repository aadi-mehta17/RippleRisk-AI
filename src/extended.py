from .study_data import STUDY, ROOT, yf
import pandas as pd
import numpy as np
EXTRA = "MRF CEATLTD BALKRISIND EXIDEIND AMARAJABAT ESCORTS ASHOKLEY TIINDIA UNOMINDA ENDURANCE SUNDRMFAST VGUARD CUMMINSIND SCHAEFFLER SKFINDIA GABRIEL SUPRAJIT JKTYRE LUMAXIND SUNDARMHLD".split()
FILE = STUDY.with_name("extended_prices.csv")
if __name__ == "__main__":
    yf.set_tz_cache_location(str(ROOT / ".cache"))
    dates = pd.read_csv(STUDY,index_col=0,parse_dates=True).index
    df=yf.download([s+".NS" for s in EXTRA],start="2019-01-01",end="2026-01-01",auto_adjust=False,threads=False,progress=False)["Adj Close"].reindex(dates)
    df.columns=df.columns.str.removesuffix(".NS")
    print(df.count())
    df=df.where(np.isfinite(df)&(df>0)).dropna(axis=1)
    if len(df.columns)>=10:
        df.to_csv(FILE,index_label="Date")
