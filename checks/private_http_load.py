"""Measure the integrated loopback service and verify its public read contracts."""
from concurrent.futures import ThreadPoolExecutor
import json
from time import perf_counter

import numpy as np
import requests

from src.storage import ROOT

BASE="http://127.0.0.1:5173/"
PATHS=("api/market/screener?venue=BSE", "api/market/overview", "api/market/news?limit=25",
       "api/models/challenger", "api/market/quality", "api/workspace")


def check(index):
    start=perf_counter()
    response=requests.get(BASE+PATHS[index%len(PATHS)],timeout=45)
    response.raise_for_status()
    if not response.json():
        raise ValueError("Empty dashboard response")
    return (perf_counter()-start)*1000


def main():
    for index in range(len(PATHS)):
        check(index)
    with ThreadPoolExecutor(6) as pool:
        times=list(pool.map(check,range(60)))
    result=dict(requests=len(times),workers=6,median_ms=float(np.median(times)),
                p95_ms=float(np.percentile(times,95)),max_ms=max(times),success=len(times))
    for path in ("api/provider/status", "api/provider/history?venue=NSE&isin=INE009A01021&days=90", "api/auth/delivery"):
        if requests.get(BASE+path,timeout=10).status_code!=401:
            raise RuntimeError("Unauthenticated access was not denied: "+path)
    if requests.get(BASE+"api/workspace",headers={"Host":"untrusted.example"},timeout=10).status_code!=400:
        raise RuntimeError("Unexpected Host header was accepted")
    target=ROOT/"documentation/private-http-benchmark.json"
    target.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(result)


if __name__=="__main__":
    main()
