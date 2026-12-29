"""Single-user API for the local RippleRisk frontend."""
from contextlib import asynccontextmanager, closing
from typing import Annotated, Literal
from uuid import uuid4
import json
import hashlib
import os
from urllib.parse import urlparse

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, ConfigDict, Field
from .storage import DB, ROOT, connect, initialize, version
from .knowledge_graph import build_graph
from .disclosed import neighborhood, trace_portfolio
from .simulation import scenario, simulate, compare_paths


class Allocation(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)
    holdings: dict[str, Annotated[float, Field(gt=0, le=1e10, strict=True)]] = Field(
        min_length=1, max_length=100, description="ISIN to current holding value in INR")


class Portfolio(Allocation):
    name: str = Field(min_length=1, max_length=80)


class Shock(Allocation):
    source: str = Field(pattern=r"^IN[A-Z0-9]{9}[0-9]$")
    mode: Literal["price_drop","production_cut"] = "price_drop"
    shock_pct: float = Field(ge=0, le=100, strict=True)
    response_pct: float = Field(default=25, ge=0, le=100, strict=True)


class Trace(Allocation):
    source: str = Field(pattern=r"^IN[A-Z0-9]{9}[0-9]$")
    depth: int = Field(default=2,ge=1,le=2,strict=True)


class Forecast(Shock):
    days: int = Field(default=20, ge=1, le=60, strict=True)
    paths: int = Field(default=1000, ge=100, le=3000, strict=True)


def stock(db, key):
    row = db.execute("SELECT * FROM stocks WHERE id=?", (key,)).fetchone()
    if not row:
        raise HTTPException(404, "Unknown security identifier")
    return dict(row)


def eligible(db, keys):
    rows = {k: stock(db,k) for k in keys}
    if any(not r["eligible"] for r in rows.values()):
        raise HTTPException(422, "Only active equities with an ISIN are supported")
    return rows


def stress(db, body):
    rows = eligible(db, set(body.holdings) | {body.source})
    graph = build_graph()
    source = rows[body.source]["nse"]
    if body.mode == "production_cut":
        if source not in graph or not graph.out_degree(source):
            raise HTTPException(422,"No hypothetical supplier links for this company")
        cuts = scenario(graph,source,body.shock_pct/100,body.response_pct/100).Haircut
        hits = {k:float(cuts.get(rows[k]["nse"],0)) for k in body.holdings}
    else:
        hits = {k:body.shock_pct/100 if k==body.source else 0 for k in body.holdings}
    values = pd.Series(body.holdings)
    deductions = values * pd.Series(hits)
    return rows, values, hits, dict(hypothetical=True, currency="INR",
        initial=round(float(values.sum()),2), loss=round(float(deductions.sum()),2),
        remaining=round(float((values-deductions).sum()),2), loss_by_isin=deductions.round(2).to_dict())


def create_app(path=DB, *, accounts=False):
    @asynccontextmanager
    async def lifespan(app):
        initialize(path)
        if accounts:
            from .accounts import initialize_accounts
            initialize_accounts(path)
        from .share_maintenance import PublicWorker
        worker = PublicWorker()
        if accounts:
            worker.start()
        try:
            yield
        finally:
            worker.close()

    api = FastAPI(title="RippleRisk AI", version="0.1.0", lifespan=lifespan,
                  description="Local single-user research API. Historical data and hypothetical scenarios.")
    hosts = ["localhost", "127.0.0.1", "testserver"]
    configured_host = urlparse(os.getenv("RR_APP_ORIGIN", "")).hostname
    if configured_host:
        hosts.append(configured_host)
    api.add_middleware(TrustedHostMiddleware,allowed_hosts=hosts)
    api.add_middleware(CORSMiddleware,
        allow_origins=[f"http://{host}:{port}" for host in ("localhost","127.0.0.1") for port in (3000,5173)],
        allow_methods=["GET","POST","PUT","DELETE"],allow_headers=["Content-Type","Authorization"])

    def session():
        # Each request owns a connection. FastAPI may schedule setup, use
        # and teardown on different workers within that request.
        with closing(connect(path, check_same_thread=False)) as db:
            yield db

    @api.get("/api/health")
    def health(db=Depends(session)):
        row = db.execute("SELECT version,coverage FROM snapshot").fetchone()
        return {"status":"ok","snapshot":json.loads(row["coverage"])["snapshot"],
                "revision":hashlib.sha256(row["version"].encode()).hexdigest()[:20],
                "reload_required":row["version"]!=version()}

    @api.get("/api/data/coverage")
    def coverage(db=Depends(session)):
        return json.loads(db.execute("SELECT coverage FROM snapshot").fetchone()[0])

    @api.get("/api/sectors")
    def sectors(db=Depends(session)):
        return [dict(r) for r in db.execute("SELECT sector,count(*) AS securities FROM stocks WHERE eligible=1 GROUP BY sector ORDER BY sector")]

    @api.get("/api/stocks")
    def stocks(q: str=Query("",max_length=100), exchange: Literal["NSE","BSE"]|None=None,
               sector: str|None=None, active_only: bool=True, simulation_only: bool=False,
               limit: int=Query(25,ge=1,le=100), offset: int=Query(0,ge=0,le=1000000), db=Depends(session)):
        clause = ["1=1"]
        params = []
        if active_only:
            clause.append("eligible=1")
        if simulation_only:
            clause.append("simulation=1")
        if exchange:
            clause.append("nse_status LIKE '%Trading list%'" if exchange=="NSE" and active_only
                          else "bse_status LIKE '%Active%'" if active_only else exchange+"<>''")
        if sector:
            clause.append("sector=?")
            params.append(sector)
        term = q.strip().upper()
        if term:
            clause.append("instr(upper(company||' '||nse||' '||bse||' '||bse_symbol||' '||isin),?)>0")
            params.append(term)
        where = " FROM stocks WHERE "+" AND ".join(clause)
        total = db.execute("SELECT count(*)"+where, params).fetchone()[0]
        items = db.execute("SELECT *"+where+""" ORDER BY CASE WHEN ?<>'' AND ? IN (nse,bse,bse_symbol,isin)
                            THEN 0 ELSE 1 END, company COLLATE NOCASE,id LIMIT ? OFFSET ?""",
                           params+[term,term,limit,offset])
        return dict(total=total,offset=offset,items=[dict(r) for r in items])

    @api.get("/api/stocks/{security_id}")
    def details(security_id: str, db=Depends(session)):
        return stock(db,security_id)

    @api.get("/api/stocks/{security_id}/history")
    def history(security_id: str, series: Literal["NSE","BSE","adjusted"]="NSE", db=Depends(session)):
        row = stock(db, security_id)
        if series=="adjusted":
            if not row["simulation"]:
                raise HTTPException(404,"No adjusted history available")
            points=db.execute("SELECT day,close FROM adjusted WHERE symbol=? ORDER BY day",(row["nse"],))
        else:
            points=db.execute("SELECT day,close,volume FROM prices WHERE isin=? AND exchange=? ORDER BY day",(row["isin"],series))
        return dict(series=series,adjusted=series=="adjusted",currency="INR",points=[dict(p) for p in points])

    @api.get("/api/relationships")
    def relationships(dataset: Literal["hypothetical","disclosed"]="hypothetical"):
        if dataset=="disclosed":
            return neighborhood()
        graph=build_graph()
        return [dict(customer=u,supplier=v,**attrs) for u,v,attrs in graph.edges(data=True)]

    @api.get("/api/network/{symbol}")
    def network(symbol: str, depth: int=Query(1,ge=1,le=2)):
        return {"symbol":symbol.upper(),"depth":depth,"links":neighborhood(symbol.upper(),depth)}

    @api.post("/api/portfolio/connections")
    def connections(body: Trace, db=Depends(session)):
        rows = eligible(db, set(body.holdings) | {body.source})
        # BSE-only equities retain their ISIN to avoid merging empty symbols.
        mapping = {key:rows[key]["nse"] or key for key in body.holdings}
        if len(set(mapping.values())) != len(mapping):
            raise HTTPException(422, "Ambiguous NSE symbols")
        try:
            result = trace_portfolio(rows[body.source]["nse"] or body.source,
                {mapping[k]:v for k,v in body.holdings.items()},body.depth)
        except ValueError as exc:
            raise HTTPException(422,str(exc)) from exc
        reverse = {v:k for k,v in mapping.items()}
        for item in result["holdings"]:
            item["isin"] = reverse[item["symbol"]]
        return result

    @api.get("/api/models/comparison")
    def comparison():
        return json.loads((ROOT/"models/ensemble.json").read_text())

    @api.get("/api/models/research")
    def research():
        return json.loads((ROOT/"models/research_2026.json").read_text())

    @api.get("/api/models/performance")
    def performance():
        return json.loads((ROOT/"models/walk_forward.json").read_text())

    @api.get("/api/models/graph-learning")
    def graph_learning():
        return json.loads((ROOT/"documentation/directed-gnn-evaluation.json").read_text())

    if not accounts:
        @api.get("/api/portfolios")
        def portfolios(db=Depends(session)):
            return [dict(id=r["id"],**json.loads(r["body"])) for r in db.execute("SELECT * FROM portfolios ORDER BY rowid")]

        @api.get("/api/portfolios/{key}")
        def get_portfolio(key: str, db=Depends(session)):
            row=db.execute("SELECT body FROM portfolios WHERE id=?",(key,)).fetchone()
            if not row:
                raise HTTPException(404,"Portfolio not found")
            return dict(id=key,**json.loads(row["body"]))

        @api.post("/api/portfolios",status_code=201)
        def save(body: Portfolio, db=Depends(session)):
            eligible(db,body.holdings)
            key=uuid4().hex
            with db:
                db.execute("INSERT INTO portfolios VALUES (?,?)",(key,body.model_dump_json()))
            return dict(id=key,**body.model_dump())

        @api.put("/api/portfolios/{key}")
        def update(key: str, body: Portfolio, db=Depends(session)):
            eligible(db,body.holdings)
            with db:
                if not db.execute("UPDATE portfolios SET body=? WHERE id=?",(body.model_dump_json(),key)).rowcount:
                    raise HTTPException(404,"Portfolio not found")
            return dict(id=key,**body.model_dump())

        @api.delete("/api/portfolios/{key}",status_code=204)
        def remove(key: str, db=Depends(session)):
            with db:
                if not db.execute("DELETE FROM portfolios WHERE id=?",(key,)).rowcount:
                    raise HTTPException(404,"Portfolio not found")

    @api.post("/api/simulate/shock")
    def shock(body: Shock, db=Depends(session)):
        return stress(db,body)[3]

    @api.post("/api/simulate/monte-carlo")
    def monte(body: Forecast, db=Depends(session)):
        rows,values,hits,result=stress(db,body)
        prices={}
        for key in values.index:
            if not rows[key]["simulation"]:
                raise HTTPException(422,f"No adjusted sample for {key}")
            prices[key]=dict(db.execute("SELECT day,close FROM adjusted WHERE symbol=? ORDER BY day",(rows[key]["nse"],)).fetchall())
        base, stressed=simulate(pd.DataFrame(prices),values,pd.Series(hits),body.days,body.paths)
        result.update(downside=compare_paths(base,stressed),paths=body.paths,days=body.days,seed=42,window="2019-2025",
                      baseline_median=np.median(base,axis=0).round(2).tolist(),
                      stressed_percentiles={str(p):np.percentile(stressed,p,axis=0).round(2).tolist() for p in (5,50,95)})
        return result

    from .routes import attach
    attach(api,session,stock,eligible,Allocation, accounts=accounts)
    if accounts:
        from .accounts import attach_accounts
        from .routes import Watch
        attach_accounts(api,path,session,eligible,Portfolio,Watch)
    return api


app=create_app()

