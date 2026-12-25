"""Repeated local CPU benchmarks. All values are measurements, not service guarantees."""
import json
from time import perf_counter
from statistics import median
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from src.simulation import simulate
from src.routes import market,news
from src.extension import original,ROOT
from src.reports import portfolio_pdf
from src.analytics import analyze


def measure(fn,n):
    times=[]
    for _ in range(n):
        t=perf_counter()
        fn()
        times.append((perf_counter()-t)*1000)
    return {"first_ms":round(times[0],2),"warm_median_ms":round(median(times[1:]),2),
            "warm_p95_ms":round(float(np.percentile(times[1:],95)),2),"runs":n}


if __name__=="__main__":
    p=original()
    a=p.iloc[:,:100]
    h=pd.Series(100000.,index=a.columns)
    shock=h*0+.10
    res={"screener":measure(lambda:market("NSE"),31),"announcements":measure(news,31),
         "portfolio_100":measure(lambda:analyze(a,h.to_dict(),.10),6),
         "simulation_100":measure(lambda:simulate(a,h,shock,60,3000),6)}
    print(res)
    (ROOT/"documentation/benchmark.json").write_text(json.dumps(res,indent=2))
    (ROOT/".local/large.pdf").write_bytes(portfolio_pdf(analyze(a,h.to_dict(),.10)))
    holdings={"TCS":200000,"ITC":150000,"RELIANCE":300000,"SBIN":150000,"MARUTI":200000}
    report=analyze(p,holdings,.35)
    (ROOT/"documentation/Portfolio-example.pdf").write_bytes(portfolio_pdf(report))
    (ROOT/"documentation/portfolio-example.json").write_text(json.dumps(report,indent=2))
