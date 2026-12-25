"""Routes shared with a future exported frontend."""
from functools import lru_cache
from bisect import bisect_left, bisect_right
from datetime import datetime, time
from typing import Literal
import json
import os
import secrets
import pandas as pd
from fastapi import Depends, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from .storage import DATA, ROOT
from .library import records,save_list
from .screener import breadth,screen
from .announcements import read_feeds
from .analytics import analyze
from .reports import portfolio_pdf


class Watch(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
    name:str=Field(min_length=1,max_length=80)
    ids:list[str]=Field(min_length=1,max_length=200)


@lru_cache(maxsize=4)
def artifact(name,stamp):
    return json.loads((ROOT/"models"/name).read_text())


def model_file(name):
    return artifact(name,(ROOT/"models"/name).stat().st_mtime_ns)


@lru_cache(maxsize=4)
def snapshot(venue,stamp):
    directory=pd.read_csv(DATA/"directory.csv",dtype=str,keep_default_na=False)
    return screen(directory,venue)


def market(venue):
    return snapshot(venue,tuple((DATA/f).stat().st_mtime_ns for f in ["directory.csv","closes.parquet"]))


@lru_cache(maxsize=2)
def news_cache(stamp):
    data=read_feeds()
    return data.loc[data["isin"].ne("")]


def news():
    return news_cache(tuple(f.stat().st_mtime_ns for f in sorted(DATA.glob("announcements_*.parquet"))))


def attach(api,session,stock,eligible,allocation, *, accounts=False):
    class Analysis(allocation):
        cap:float=Field(default=1,gt=0,le=1,strict=True)

    @api.middleware("http")
    async def local_access(request,call_next):
        token=os.getenv("RIPPLERISK_API_TOKEN")
        if token and request.method!="OPTIONS":
            given=request.headers.get("authorization","")
            if not secrets.compare_digest(given.encode(),("Bearer "+token).encode()):
                return JSONResponse({"detail":"Authentication required"},status_code=401)
        response=await call_next(request)
        response.headers["Cache-Control"]="no-store"
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Referrer-Policy"]="no-referrer"
        response.headers["Permissions-Policy"]="camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"]="object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        return response

    @api.get("/api/models/multi-sector")
    def study():
        return model_file("multi_sector.json")

    @api.get("/api/models/challenger")
    def challenger(db=Depends(session)):
        if not (ROOT/"models"/"challenger.json").is_file():
            raise HTTPException(503,"The challenger study has not been generated.")
        report=model_file("challenger.json")
        as_of=report["as_of"]
        available=db.execute("SELECT count(DISTINCT day) FROM prices WHERE exchange='NSE' AND day>?",(as_of,)).fetchone()[0]
        result_path=ROOT/".local/frozen-model-review.json"
        result=json.loads(result_path.read_text(encoding="utf-8")) if result_path.is_file() else None
        if result and (result.get("score_as_of")!=as_of or available<20):
            result=None
        return {**report,"checkpoint":{"as_of":as_of,"available_sessions":available,"required_sessions":20,"result":result}}

    @api.get("/api/stocks/{security_id}/explanation")
    def explain(security_id:str,db=Depends(session)):
        row=stock(db,security_id)
        info=model_file("multi_sector.json")
        record=model_file("explanations.json").get(row["nse"])
        if not row["simulation"] or not record:
            raise HTTPException(404,"Outside the historical study")
        return dict(isin=security_id,as_of=info["as_of"],target=info["target"],
                    model=info["selected"],experimental=True,**record)

    @api.get("/api/market/overview")
    def overview():
        return {venue:breadth(market(venue)) for venue in ("NSE","BSE")}

    @api.get("/api/market/screener")
    def screener(venue:Literal["NSE","BSE"]="NSE",sector:str|None=None,
                 sort:Literal["change_1","change_5","change_20","close","volume"]="change_1",
                 descending:bool=True,offset:int=Query(0,ge=0),limit:int=Query(25,ge=1,le=200)):
        data=market(venue)
        if sector:
            data=data[data.Sector.eq(sector)]
        result=data.sort_values(sort,ascending=not descending).iloc[offset:offset+limit]
        return dict(venue=venue,adjusted=False,total=len(data),items=json.loads(result.to_json(orient="records")))

    @api.get("/api/market/news")
    def filings(venue:Literal["NSE","BSE"]|None=None,isin:str|None=None,
                tone:Literal["Neutral","Favourable","Adverse","Unclear"]|None=None,
                event:str|None=Query(None,max_length=80),q:str|None=Query(None,max_length=120),
                offset:int=Query(0,ge=0),limit:int=Query(25,ge=1,le=200),db=Depends(session)):
        data=news()
        for field,value in [("venue",venue),("isin",isin),("tone",tone),("event",event)]:
            if value:
                data=data[data[field].eq(value)]
        if q and q.strip():
            term=q.strip().casefold()
            data=data[data.company.str.casefold().str.contains(term,regex=False)|data.excerpt.str.casefold().str.contains(term,regex=False)]
        items=data.iloc[offset:offset+limit].to_dict("records")
        sessions={venue:[r[0] for r in db.execute("SELECT DISTINCT day FROM prices WHERE exchange=? ORDER BY day",(venue,))]
                  for venue in {item["venue"] for item in items}}
        for item in items:
            item["observed_change"]=None
            try:
                stamp=datetime.fromisoformat(item["date"])
            except ValueError:
                continue
            dates=sessions[item["venue"]]
            day=stamp.date().isoformat()
            index=bisect_left(dates,day) if stamp.time()<time(15,30) else bisect_right(dates,day)
            if not 0<index<len(dates):
                continue
            first,last=dates[index-1],dates[index]
            prices=dict(db.execute("SELECT day,close FROM prices WHERE exchange=? AND isin=? AND day IN (?,?)",
                                   (item["venue"],item["isin"],first,last)))
            if first in prices and last in prices and prices[first]>0:
                item["observed_change"]={"from":first,"to":last,"return":prices[last]/prices[first]-1}
        return dict(total=len(data),method="Rule-based filing labels and observed unadjusted close changes",
                    items=items)

    if not accounts:
        @api.get("/api/watchlists")
        def lists(db=Depends(session)):
            return records(db,"watchlists")

        def persist(body,db,key=None):
            try:
                return save_list(db,body.name,body.ids,key)
            except ValueError as e:
                raise HTTPException(422,str(e)) from e
            except KeyError as e:
                raise HTTPException(404,"Unknown watchlist") from e

        @api.post("/api/watchlists",status_code=201)
        def add_list(body:Watch,db=Depends(session)):
            return persist(body,db)

        @api.put("/api/watchlists/{key}")
        def edit_list(key:str,body:Watch,db=Depends(session)):
            return persist(body,db,key)

        @api.delete("/api/watchlists/{key}",status_code=204)
        def delete_list(key:str,db=Depends(session)):
            with db:
                if not db.execute("DELETE FROM watchlists WHERE id=?",(key,)).rowcount:
                    raise HTTPException(404,"Unknown watchlist")

    def compare(body,db):
        stocks=eligible(db,body.holdings)
        prices={}
        for key,row in stocks.items():
            if not row["simulation"]:
                raise HTTPException(422,"No adjusted sample for "+key)
            prices[key]=dict(db.execute("SELECT day,close FROM adjusted WHERE symbol=? ORDER BY day",
                                        (row["nse"],)).fetchall())
        frame=pd.DataFrame(prices)
        frame.index=pd.to_datetime(frame.index)
        try:
            return analyze(frame,body.holdings,body.cap)
        except ValueError as e:
            raise HTTPException(422,str(e)) from e

    @api.post("/api/portfolio/analyze")
    def analytics(body:Analysis,db=Depends(session)):
        return compare(body,db)

    @api.post("/api/reports/portfolio",response_class=Response)
    def report(body:Analysis,db=Depends(session)):
        return Response(portfolio_pdf(compare(body,db)),media_type="application/pdf",
                        headers={"Content-Disposition":"attachment; filename=portfolio.pdf"})
