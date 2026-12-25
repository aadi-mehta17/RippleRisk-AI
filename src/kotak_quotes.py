"""Read-only Kotak Neo market-data adapter; never creates trading sessions."""
import csv
import json
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from io import StringIO
from math import isfinite
from time import monotonic, sleep, time
from urllib.parse import quote, urlsplit

import requests
from fastapi import HTTPException

HOST = "https://mis.kotaksecurities.com"
BASE = HOST + "/script-details/1.0"
INDEX_MAP = {
    "NSE_INDEX|Nifty 50": "nse_cm|Nifty 50",
    "BSE_INDEX|SENSEX": "bse_cm|SENSEX",
    "NSE_INDEX|Nifty Bank": "nse_cm|Nifty Bank",
}
MASTER_CACHE = {}
HISTORY_CACHE = {}


def cached_history(path, key, rows=None):
    """Store completed daily windows without credentials or account details."""
    if path is None:
        return None
    identity = "|".join(map(str,key))
    try:
        with closing(sqlite3.connect(path,timeout=5)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS windows(
                       identity TEXT PRIMARY KEY, received REAL NOT NULL, body TEXT NOT NULL)""")
            if rows is not None:
                db.execute("DELETE FROM windows WHERE received<?",(time()-7*86400,))
                db.execute("INSERT OR REPLACE INTO windows VALUES (?,?,?)",
                           (identity,time(),json.dumps(list(rows.values()),allow_nan=False)))
                return None
            record=db.execute("SELECT body FROM windows WHERE identity=? AND received>?",
                              (identity,time()-86400)).fetchone()
            if record:
                return {date.fromisoformat(item["day"]):item for item in json.loads(record[0])}
    except (sqlite3.Error, ValueError, KeyError, TypeError):
        return None


def market_get(path, token):
    response = requests.get(BASE + path, headers={"Authorization": token, "Accept": "application/json"},
                            timeout=10, allow_redirects=False)
    if response.status_code in (401, 403) or (response.status_code == 424 and "consumer key" in response.text.lower() and "invalid" in response.text.lower()):
        raise HTTPException(503, "Kotak Neo rejected the API token. Check the active application token in your Neo dashboard.")
    if response.status_code == 429:
        raise HTTPException(429, "Kotak Neo is temporarily rate limiting requests. Wait before refreshing.")
    response.raise_for_status()
    return response.json()


def instrument_map(segment, token):
    cached = MASTER_CACHE.get(segment)
    if cached and monotonic() - cached[0] < 3600:
        return cached[1]
    paths = market_get("/masterscrip/file-paths", token)["data"]["filesPaths"]
    matches = []
    for path in paths:
        url = urlsplit(path)
        if (url.scheme == "https" and url.hostname == "lapi.kotaksecurities.com"
                and url.path.rsplit("/", 1)[-1] in {f"{segment}-v1.csv", f"{segment}.csv", "nse_com.csv" if segment == "nse_cm" else ""}):
            matches.append(path)
    if not matches:
        raise ValueError("Missing Kotak cash instrument master")
    path = next((p for p in matches if p.endswith("-v1.csv")), matches[0])
    response = requests.get(path, timeout=20, allow_redirects=False)
    response.raise_for_status()
    rows = csv.DictReader(StringIO(response.content.decode("utf-8-sig")))
    instruments = {}
    for row in rows:
        isin = (row.get("pISIN") or "").strip().upper()
        symbol = (row.get("pSymbol") or "").strip()
        if isin and symbol.isdigit():
            instruments.setdefault(isin, set()).add(symbol)
    if not instruments:
        raise ValueError("No usable Kotak cash instruments")
    unique = {isin: next(iter(symbols)) for isin, symbols in instruments.items() if len(symbols) == 1}
    MASTER_CACHE[segment] = (monotonic(), unique)
    return unique


def kotak_snapshot(keys, token):
    # The production endpoint rejected exactly 50 even though the docs advertise 50.
    if len(keys) > 40:
        return [item for start in range(0, len(keys), 40) for item in kotak_snapshot(keys[start:start + 40], token)]
    lookup = {}
    for key in keys:
        if key in INDEX_MAP:
            lookup[INDEX_MAP[key]] = key
        else:
            prefix, isin = key.split("|", 1)
            segment = {"NSE_EQ": "nse_cm", "BSE_EQ": "bse_cm"}[prefix]
            symbol = instrument_map(segment, token).get(isin)
            if symbol:
                lookup[f"{segment}|{symbol}"] = key
    if not lookup:
        return []
    query = quote(",".join(lookup), safe=",|")
    payload = market_get(f"/quotes/neosymbol/{query}/all", token)
    if not isinstance(payload, list):
        raise ValueError("Invalid Kotak quote response")
    rows = {}
    for entry in payload:
        identity = f"{entry.get('exchange')}|{entry.get('exchange_token')}"
        key = lookup.get(identity)
        if key is None:
            continue
        try:
            price = float(entry["ltp"])
        except (KeyError, TypeError, ValueError):
            continue
        if not isfinite(price) or price <= 0:
            continue
        try:
            timestamp = datetime.fromtimestamp(int(entry.get("lstup_time", 0)), timezone.utc)
            traded = timestamp.isoformat() if timestamp.year >= 2000 else None
        except (OverflowError, OSError, TypeError, ValueError):
            traded = None
        rows[key] = {"key": key, "symbol": str(entry.get("display_symbol") or key.split("|", 1)[1]),
                     "price": price, "traded_at": traded}
    return [rows[key] for key in keys if key in rows]


def historical_candles(venue, isin, start, end, token, cache_path=None):
    segment = {"NSE": "nse_cm", "BSE": "bse_cm"}[venue]
    symbol = instrument_map(segment, token).get(isin)
    if not symbol:
        raise HTTPException(404, "Kotak Neo does not have an unambiguous instrument for this listing.")
    rows = {}
    last = end
    complete = True
    while last >= start:
        cursor = max(start, last - timedelta(days=89))
        key = (venue, isin, cursor, last)
        cached = HISTORY_CACHE.get(key)
        if cached and monotonic() - cached[0] < 3600:
            rows.update(cached[1])
            last = cursor - timedelta(days=1)
            continue
        persisted=cached_history(cache_path,key)
        if persisted is not None:
            rows.update(persisted)
            last=cursor-timedelta(days=1)
            continue
        try:
            url=HOST + "/market-data/1.0/historical/details"
            params={
                "neosymbol": f"{segment}|{symbol}", "fromdate": cursor.isoformat(),
                "todate": last.isoformat(), "interval": "D"}
            headers={"Authorization": token, "Content-Type": "application/json"}
            response = requests.get(url,params=params,headers=headers,timeout=15,allow_redirects=False)
            if response.status_code in (502,503,504) and not response.headers.get("Retry-After"):
                sleep(2)
                response = requests.get(url,params=params,headers=headers,timeout=15,allow_redirects=False)
            if response.status_code == 429:
                raise HTTPException(429, "Kotak Neo is temporarily rate limiting historical requests. Try again later.")
            response.raise_for_status()
            payload = response.json()
            if str(payload.get("status", "")).lower() != "success":
                raise ValueError("Invalid historical response")
            candles = payload["data"]["candles"]
        except (requests.RequestException, HTTPException, KeyError, TypeError, ValueError):
            if not rows:
                raise
            complete = False
            break
        chunk = {}
        for candle in candles:
            try:
                day = date.fromisoformat(candle[0][:10])
                opening, high, low, close, volume = map(float, candle[1:6])
            except (IndexError, TypeError, ValueError):
                continue
            if not (cursor <= day <= last and all(isfinite(v) for v in (opening, high, low, close, volume))
                    and 0 < low <= min(opening, close) <= max(opening, close) <= high and volume >= 0):
                continue
            chunk[day] = {"day": day.isoformat(), "open": opening, "high": high, "low": low,
                          "close": close, "volume": volume}
        if len(HISTORY_CACHE) >= 128:
            HISTORY_CACHE.pop(next(iter(HISTORY_CACHE)))
        HISTORY_CACHE[key] = (monotonic(), chunk)
        cached_history(cache_path,key,chunk)
        rows.update(chunk)
        last = cursor - timedelta(days=1)
    return {"complete": complete, "items": [rows[day] for day in sorted(rows)]}
