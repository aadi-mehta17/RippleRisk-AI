import requests,pandas as pd
from .daily import DATA

def collect(path=DATA/"raw"/"market.csv"):
    fields=["name","description","isin","sector","industry","exchange","type"]
    response=requests.post("https://scanner.tradingview.com/india/scan",json={"columns":fields,"range":[0,15000]},timeout=35)
    response.raise_for_status()
    payload=response.json()
    frame=pd.DataFrame([row["d"] for row in payload["data"]],columns=fields)
    if len(frame)<payload["totalCount"] or len(frame)<5000:
        raise ValueError("Incomplete market reference")
    frame=frame[frame.exchange.isin(["NSE","BSE"]) & frame.type.eq("stock")]
    print(frame.shape,frame.sector.value_counts().to_dict())
    frame.to_csv(path,index=False)

if __name__=="__main__":collect()
