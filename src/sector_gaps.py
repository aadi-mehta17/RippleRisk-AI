import yfinance as yf
import pandas as pd
from .profiles import fallback,DATA
import time,json

def collect():
    yf.set_tz_cache_location(str(DATA.parent/".cache"))
    d=pd.read_csv(DATA/"directory.csv",dtype=str,keep_default_na=False)
    b=pd.read_csv(DATA/"raw/market.csv")
    unknown=d[(d.Active=="True")&(d.Type=="Company security")&~d.ISIN.isin(b.dropna(subset=["sector"])["isin"])]
    path=DATA/"raw"/"yahoo_sector.json"
    results=json.loads(path.read_text()) if path.exists() else {}
    for row in unknown[fallback(unknown).eq("")].itertuples():
        ticker=row.NSE+".NS" if row.NSE else row.BSE_ID+".BO"
        if not ticker[:-3] or row.ISIN in results:continue
        try:
            info=yf.Ticker(ticker).get_info()
            if info.get("sector") and info.get("symbol")==ticker:
                results[row.ISIN]=[ticker,info.get("longName",""),info["sector"],info.get("industry","")]
                path.write_text(json.dumps(results))
        except Exception as exc:
            if "rate limit" in str(exc).lower():break
        time.sleep(.5)
    print(len(results))
if __name__=="__main__":collect()
