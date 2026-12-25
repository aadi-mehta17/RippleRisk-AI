"""Local account authentication and account-owned collections."""
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import time
from collections import deque
from contextlib import closing
from threading import Lock, BoundedSemaphore
from uuid import uuid4
from typing import Annotated, Literal

from fastapi import Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .storage import connect

COOKIE = "rr_session"
TTL = 12 * 3600
SLOTS = BoundedSemaphore(2)
LOCK = Lock()
ATTEMPTS = deque()


class Credentials(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=12, max_length=128)


class WorkspaceModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


Identifier = Annotated[str, Field(min_length=1,max_length=100)]
Label = Annotated[str, Field(min_length=1,max_length=100)]
Positive = Annotated[float, Field(gt=0,le=1e12,strict=True)]


class WorkspaceHolding(WorkspaceModel):
    id: Identifier
    shares: Positive
    cost: Positive | None = None


class WorkspacePortfolio(WorkspaceModel):
    id: Identifier
    market: Literal["exchange","demo"] | None = None
    name: Label
    holdings: list[WorkspaceHolding] = Field(max_length=100)


class WorkspaceThreshold(WorkspaceModel):
    direction: Literal["above","below"]
    target: Positive


class WorkspaceWatchlist(WorkspaceModel):
    id: Identifier
    name: Label
    symbols: list[Identifier] = Field(max_length=200)
    alerts: dict[Identifier,WorkspaceThreshold] = Field(max_length=200)


class WorkspaceAlerts(WorkspaceModel):
    high: bool
    watch: bool
    info: bool


class WorkspaceState(WorkspaceModel):
    owner: Identifier
    revision: int = Field(ge=0,lt=2**31,strict=True)
    profile: Label
    dark: bool
    format: Literal["PDF","CSV","Excel"]
    enabledAlerts: WorkspaceAlerts
    portfolios: list[WorkspacePortfolio] = Field(min_length=1,max_length=30)
    watchlists: list[WorkspaceWatchlist] = Field(max_length=30)

    @model_validator(mode="after")
    def unique_ids(self):
        for records in (self.portfolios,self.watchlists,*(p.holdings for p in self.portfolios)):
            if len({r.id for r in records}) != len(records):
                raise ValueError("Duplicate identifiers in saved workspace")
        for p in self.portfolios:
            if p.market == "exchange" and any(not re.fullmatch(r"IN[A-Z0-9]{9}[0-9]", h.id) for h in p.holdings):
                raise ValueError("Exchange holdings require valid ISINs")
        return self


def initialize_accounts(path):
    with closing(connect(path)) as db, db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS accounts(
            id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL,
            salt TEXT NOT NULL, password_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(
            digest TEXT PRIMARY KEY, owner TEXT NOT NULL, expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS account_records(
            owner TEXT NOT NULL, kind TEXT NOT NULL, id TEXT PRIMARY KEY, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS account_workspaces(
            owner TEXT PRIMARY KEY, revision INTEGER NOT NULL, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS verified_emails(owner TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS email_codes(
            digest TEXT PRIMARY KEY, owner TEXT NOT NULL, purpose TEXT NOT NULL, expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS google_flows(
            digest TEXT PRIMARY KEY, verifier TEXT NOT NULL, expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS google_identities(subject TEXT PRIMARY KEY, owner TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS google_link_flows(digest TEXT PRIMARY KEY, verifier TEXT NOT NULL,
            owner TEXT NOT NULL, session_digest TEXT NOT NULL, expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS email_alert_preferences(owner TEXT PRIMARY KEY,enabled INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS email_alert_delivery(
            owner TEXT NOT NULL, event TEXT NOT NULL, PRIMARY KEY(owner,event));
        CREATE INDEX IF NOT EXISTS account_records_owner ON account_records(owner,kind);
        """)


def password_hash(password, salt):
    with SLOTS:
        return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt),
                              n=2**17, r=8, p=1, maxmem=160*1024*1024).hex()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def rate_limit():
    now = time.monotonic()
    with LOCK:
        while ATTEMPTS and ATTEMPTS[0] < now-60:
            ATTEMPTS.popleft()
        if len(ATTEMPTS)>=12:
            raise HTTPException(429,"Too many login or registration attempts. Try again in a minute.")
        ATTEMPTS.append(now)


def attach_accounts(api, path, session, eligible, portfolio_model, watch_model):
    @api.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError):
        if request.url.path in {"/api/auth/login", "/api/auth/register", "/api/auth/recovery/confirm"}:
            return JSONResponse({"detail":"Enter a valid email and a password of 12 to 128 characters."},
                                status_code=422)
        return await request_validation_exception_handler(request,error)

    def current(request: Request, db=Depends(session)):
        token = request.cookies.get(COOKIE)
        row = db.execute("""SELECT a.id,a.email FROM sessions s JOIN accounts a ON a.id=s.owner
                            WHERE s.digest=? AND s.expires>?""",
                         (digest(token or ""),int(time.time()))).fetchone()
        if not row:
            raise HTTPException(401,"Sign in required")
        return dict(row)

    def same_origin(request: Request):
        origin = request.headers.get("origin")
        if origin != str(request.base_url).rstrip("/"):
            raise HTTPException(403,"Invalid request origin")

    def issue(db, user, response, request):
        token = secrets.token_urlsafe(32)
        with db:
            db.execute("DELETE FROM sessions WHERE expires<=? OR digest=?",
                       (int(time.time()),digest(request.cookies.get(COOKIE,""))))
            db.execute("INSERT INTO sessions VALUES (?,?,?)",
                       (digest(token),user["id"],int(time.time())+TTL))
        response.set_cookie(COOKIE,token,max_age=TTL,httponly=True,samesite="strict",
                            secure=request.url.scheme=="https",path="/")
        return user

    @api.post("/api/auth/register",dependencies=[Depends(same_origin)])
    def register(body: Credentials, response: Response, request: Request, db=Depends(session)):
        rate_limit()
        email=body.email.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):
            raise HTTPException(422,"Enter a valid email address")
        user=dict(id=uuid4().hex,email=email)
        salt=secrets.token_hex(16)
        hashed=password_hash(body.password,salt)
        try:
            with db:
                db.execute("INSERT INTO accounts VALUES (?,?,?,?)",(user["id"],email,salt,hashed))
        except sqlite3.IntegrityError:
            raise HTTPException(409,"Account could not be created")
        return issue(db,user,response,request)

    @api.post("/api/auth/login",dependencies=[Depends(same_origin)])
    def login(body: Credentials,response: Response,request: Request,db=Depends(session)):
        rate_limit()
        row=db.execute("SELECT * FROM accounts WHERE email=?",(body.email.strip().lower(),)).fetchone()
        candidate=password_hash(body.password,row["salt"] if row else "00"*16)
        if not hmac.compare_digest(candidate,(row["password_hash"] or "00"*64) if row else "00"*64) or not row:
            raise HTTPException(401,"Invalid email or password")
        return issue(db,dict(id=row["id"],email=row["email"]),response,request)

    from .account_delivery import attach_delivery
    attach_delivery(api,session,current,same_origin,issue,digest,password_hash,rate_limit)
    from .private_providers import attach_optional
    attach_optional(api,session,current,same_origin)

    @api.get("/api/auth/me")
    def me(user=Depends(current)):
        return user

    @api.post("/api/auth/logout",dependencies=[Depends(same_origin)])
    def logout(request: Request,response: Response,db=Depends(session)):
        with db:
            db.execute("DELETE FROM sessions WHERE digest=?",(digest(request.cookies.get(COOKIE,"")),))
        response.delete_cookie(COOKIE,path="/",samesite="strict",httponly=True)
        return {"ok":True}

    @api.get("/api/auth/workspace")
    def get_workspace(user=Depends(current),db=Depends(session)):
        row=db.execute("SELECT revision,body FROM account_workspaces WHERE owner=?",
                       (user["id"],)).fetchone()
        if not row:
            return {"owner":user["id"],"state":None}
        return {"owner":user["id"],"state":dict(revision=row["revision"],**json.loads(row["body"]))}

    @api.put("/api/auth/workspace",dependencies=[Depends(same_origin)])
    def save_workspace(body: WorkspaceState,user=Depends(current),db=Depends(session)):
        if body.owner!=user["id"]:
            raise HTTPException(409,"The signed-in account changed. Reload before saving.")
        next_revision=body.revision+1
        data=body.model_dump_json(exclude={"revision","owner"},exclude_none=True)
        with db:
            if body.revision==0:
                count=db.execute("INSERT OR IGNORE INTO account_workspaces VALUES (?,?,?)",
                                 (user["id"],next_revision,data)).rowcount
            else:
                count=db.execute("""UPDATE account_workspaces SET revision=?,body=?
                                    WHERE owner=? AND revision=?""",
                                 (next_revision,data,user["id"],body.revision)).rowcount
            if count!=1:
                raise HTTPException(409,"This workspace changed in another tab. Reload before saving again.")
        return {"revision":next_revision}

    def collection(kind, model):
        def list_records(user=Depends(current),db=Depends(session)):
            return [dict(id=r["id"],**json.loads(r["body"])) for r in db.execute(
                "SELECT id,body FROM account_records WHERE owner=? AND kind=? ORDER BY rowid",(user["id"],kind))]

        def validate(body,db):
            if kind=="portfolios":
                eligible(db,body.holdings)
            else:
                body.ids=list(dict.fromkeys(body.ids))
                eligible(db,body.ids)

        def get_record(key:str,user=Depends(current),db=Depends(session)):
            r=db.execute("SELECT body FROM account_records WHERE id=? AND owner=? AND kind=?",
                         (key,user["id"],kind)).fetchone()
            if not r:
                raise HTTPException(404,"Record not found")
            return dict(id=key,**json.loads(r["body"]))

        def create(body:model,user=Depends(current),db=Depends(session)):
            validate(body,db)
            key=uuid4().hex
            with db:
                db.execute("INSERT INTO account_records VALUES (?,?,?,?)",
                           (user["id"],kind,key,body.model_dump_json()))
            return dict(id=key,**body.model_dump())

        def update(key:str,body:model,user=Depends(current),db=Depends(session)):
            validate(body,db)
            with db:
                count=db.execute("UPDATE account_records SET body=? WHERE id=? AND owner=? AND kind=?",
                                 (body.model_dump_json(),key,user["id"],kind)).rowcount
                if not count:
                    raise HTTPException(404,"Record not found")
            return dict(id=key,**body.model_dump())

        def remove(key:str,user=Depends(current),db=Depends(session)):
            with db:
                if not db.execute("DELETE FROM account_records WHERE id=? AND owner=? AND kind=?",
                                  (key,user["id"],kind)).rowcount:
                    raise HTTPException(404,"Record not found")

        base="/api/"+kind
        api.add_api_route(base,list_records,methods=["GET"],name="list_"+kind)
        api.add_api_route(base+"/{key}",get_record,methods=["GET"],name="get_"+kind)
        api.add_api_route(base,create,methods=["POST"],status_code=201,dependencies=[Depends(same_origin)],name="create_"+kind)
        api.add_api_route(base+"/{key}",update,methods=["PUT"],dependencies=[Depends(same_origin)],name="update_"+kind)
        api.add_api_route(base+"/{key}",remove,methods=["DELETE"],status_code=204,dependencies=[Depends(same_origin)],name="delete_"+kind)

    collection("portfolios",portfolio_model)
    collection("watchlists",watch_model)
