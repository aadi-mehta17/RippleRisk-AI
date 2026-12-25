from concurrent.futures import ThreadPoolExecutor
import requests,time,json,numpy as np
def check(i):
    path=['market/screener?venue=BSE','market/overview','market/news','models/multi-sector'][i%4]
    start=time.perf_counter()
    response=requests.get("http://127.0.0.1:8000/api/"+path,timeout=12)
    response.raise_for_status()
    assert response.json()
    return (time.perf_counter()-start)*1000
with ThreadPoolExecutor(3) as pool:
    times=list(pool.map(check,range(40)))
result=dict(requests=len(times),workers=3,median_ms=np.median(times),p95_ms=np.percentile(times,95))
print(result)
open("documentation/http-benchmark.json","w").write(json.dumps(result,indent=2))
