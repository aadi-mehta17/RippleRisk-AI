"""Cache new public filings, plus adjusted event-window prices via Yahoo Chart."""
import io
import json
from datetime import date, timedelta, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "data/confirmed_disruptions.json").read_text())
CACHE = ROOT / ".local/confirmed-disruptions"
CACHE.mkdir(parents=True,exist_ok=True)


def fetch(url):
    req = Request(url, headers={"User-Agent":"Mozilla/5.0"})
    with urlopen(req, timeout=20) as response:
        return response.read()


def prices(symbol, start):
    epoch = datetime.fromisoformat(start).replace(tzinfo=timezone.utc)
    args = f"period1={int(epoch.timestamp())}&period2={int((epoch+timedelta(days=60)).timestamp())}&interval=1d"
    path = "/v8/finance/chart/" + quote(symbol,safe="") + "?" + args
    try:
        payload = fetch("https://query1.finance.yahoo.com" + path)
    except OSError:
        payload = fetch("https://query2.finance.yahoo.com" + path)
    result = json.loads(payload)["chart"]["result"][0]
    # Exchange trading date, derived from quote timestamp and exchange offset.
    tz = timezone(timedelta(seconds=result["meta"]["gmtoffset"]))
    return {datetime.fromtimestamp(t,tz).date().isoformat():v for t,v in
            zip(result["timestamp"],result["indicators"]["adjclose"][0]["adjclose"]) if v is not None}


if __name__ == "__main__":
    for case in CASES:
        key = case["id"]
        if case["pages"] and not (CACHE / f"{key}.json").exists():
            reader = PdfReader(io.BytesIO(fetch(case["url"])))
            pages = [" ".join((p.extract_text() or "").split()) for p in reader.pages]
            assert all(pages[n-1] for n in case["pages"])
            (CACHE / f"{key}.json").write_text(json.dumps(pages),encoding="utf-8")
        for sym in [*case["securities"],case["benchmark"]]:
            if (CACHE / f"{key}-{sym}.json").exists():
                continue
            try:
                panel = prices(sym,case["date"])
                (CACHE / f"{key}-{sym}.json").write_text(json.dumps(panel))
                print(sym,len(panel),flush=True)
            except Exception as exc:
                print(sym, str(exc),flush=True)
