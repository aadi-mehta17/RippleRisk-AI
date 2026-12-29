"""Optional local SMTP delivery and Google OAuth connection."""
import base64
from dataclasses import dataclass
from email.message import EmailMessage
import hashlib
import hmac
import logging
import os
import secrets
import smtplib
import ssl
import time
from urllib.parse import urlencode, urlsplit
from uuid import uuid4

import requests
from fastapi import BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

GOOGLE_AUTHORIZE = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO = "https://openidconnect.googleapis.com/v1/userinfo"
OAUTH_COOKIE = "rr_google_state"
LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class Mail:
    host: str
    port: int
    sender: str
    username: str
    password: str

    def send(self, recipient, subject, body):
        msg = EmailMessage()
        msg["From"] = self.sender
        msg["To"] = recipient
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP_SSL(self.host,self.port,timeout=10,context=ssl.create_default_context()) as server:
            if self.username:
                server.login(self.username,self.password)
            server.send_message(msg)


def mail_config():
    host, sender = os.getenv("RR_SMTP_HOST",""), os.getenv("RR_SMTP_SENDER","")
    username, password = os.getenv("RR_SMTP_USERNAME",""), os.getenv("RR_SMTP_PASSWORD","")
    if not host or not sender or bool(username)!=bool(password):
        return None
    try:
        port = int(os.getenv("RR_SMTP_PORT","465"))
        return Mail(host,port,sender,username,password) if 1<=port<=65535 else None
    except ValueError:
        return None


def configured_origin():
    origin=os.getenv("RR_APP_ORIGIN","http://127.0.0.1:5173").rstrip("/")
    url=urlsplit(origin)
    if url.username or url.password or url.path or url.query or url.fragment or not url.hostname:
        raise HTTPException(503,"The local application origin is misconfigured.")
    if url.scheme!="https" and not (url.scheme=="http" and url.hostname in {"127.0.0.1","localhost"}):
        raise HTTPException(503,"The application origin must use HTTPS or local loopback.")
    return origin


def google_config():
    client, secret = os.getenv("RR_GOOGLE_CLIENT_ID",""), os.getenv("RR_GOOGLE_CLIENT_SECRET","")
    return (client,secret) if client and secret else None


class EmailRequest(BaseModel):
    email: str = Field(max_length=254)


class EmailCode(BaseModel):
    code: str = Field(min_length=32,max_length=128)


class ResetRequest(EmailCode):
    password: str = Field(min_length=12,max_length=128)


class AlertOptIn(BaseModel):
    enabled: bool


def send_safely(mail, email, subject, message):
    try:
        mail.send(email,subject,message)
    except (OSError, ValueError, smtplib.SMTPException):
        LOGGER.warning("RippleRisk email delivery failed. Check local SMTP configuration.")


def google_profile(client, secret, code, verifier, callback):
    response=requests.post(GOOGLE_TOKEN,data={
        "code":code,"client_id":client,"client_secret":secret,
        "redirect_uri":callback,"grant_type":"authorization_code","code_verifier":verifier,
    },timeout=10)
    response.raise_for_status()
    token=response.json()["access_token"]
    profile=requests.get(GOOGLE_USERINFO,headers={"Authorization":"Bearer "+token},timeout=10)
    profile.raise_for_status()
    return profile.json()


def attach_delivery(api, session, current, same_origin, issue, digest, password_hash, rate_limit):
    protected=[Depends(same_origin)]

    def verified(db, owner):
        return db.execute("SELECT 1 FROM verified_emails WHERE owner=?",(owner,)).fetchone() is not None

    def add_code(db, owner, purpose):
        code=secrets.token_urlsafe(32)
        now=int(time.time())
        with db:
            db.execute("DELETE FROM email_codes WHERE expires<=? OR (owner=? AND purpose=?)",
                       (now,owner,purpose))
            db.execute("INSERT INTO email_codes VALUES (?,?,?,?)",(digest(code),owner,purpose,now+1800))
        return code

    def token_owner(db, code, purpose):
        row=db.execute("SELECT owner FROM email_codes WHERE digest=? AND purpose=? AND expires>?",
                       (digest(code),purpose,int(time.time()))).fetchone()
        if not row:
            raise HTTPException(400,"This link is invalid or expired. Request a new one.")
        return row["owner"]

    def consume(db, code, purpose):
        row=db.execute("""DELETE FROM email_codes WHERE digest=? AND purpose=? AND expires>?
                          RETURNING owner""",(digest(code),purpose,int(time.time()))).fetchone()
        if not row:
            raise HTTPException(400,"This link is invalid or expired. Request a new one.")
        return row["owner"]

    @api.get("/api/auth/providers")
    def providers():
        from .storage import ROOT
        return {"email":mail_config() is not None,"google":google_config() is not None,
                "password":True,"shared":(ROOT / ".local/public-instance.json").is_file()}

    @api.get("/api/auth/delivery")
    def delivery(user=Depends(current), db=Depends(session)):
        owner=user["id"]
        opted=db.execute("SELECT enabled FROM email_alert_preferences WHERE owner=?",(owner,)).fetchone()
        return {"verified":verified(db,owner),"email_alerts":bool(opted and opted[0]),
                "mail_configured":mail_config() is not None,"google_configured":google_config() is not None,
                "google_linked":db.execute("SELECT 1 FROM google_identities WHERE owner=?",(owner,)).fetchone() is not None}

    @api.post("/api/auth/verification",dependencies=protected)
    def verification(background: BackgroundTasks,user=Depends(current),db=Depends(session)):
        mail=mail_config()
        if not mail:
            raise HTTPException(503,"Email delivery has not been configured.")
        rate_limit()
        if not verified(db,user["id"]):
            origin=configured_origin()
            code=add_code(db,user["id"],"verify")
            background.add_task(send_safely,mail,user["email"],"Verify your RippleRisk email",
                                f"Open {origin}/#login?verify={code} in the browser running RippleRisk. This link expires in 30 minutes.")
        return {"ok":True}

    @api.post("/api/auth/verification/confirm",dependencies=protected)
    def confirm(body: EmailCode,db=Depends(session)):
        with db:
            owner=consume(db,body.code,"verify")
            db.execute("INSERT OR IGNORE INTO verified_emails VALUES (?)",(owner,))
        return {"ok":True}

    @api.post("/api/auth/recovery",dependencies=protected)
    def recovery(body: EmailRequest,background: BackgroundTasks,db=Depends(session)):
        mail=mail_config()
        if not mail:
            raise HTTPException(503,"Email delivery has not been configured.")
        rate_limit()
        row=db.execute("""SELECT a.id,a.email FROM accounts a JOIN verified_emails v ON a.id=v.owner
                          WHERE a.email=? AND a.password_hash<>''""",(body.email.strip().lower(),)).fetchone()
        origin=configured_origin()
        if row:
            code=add_code(db,row["id"],"reset")
            background.add_task(send_safely,mail,row["email"],"Reset your RippleRisk password",
                                f"Open {origin}/#login?reset={code} in the browser running RippleRisk. This link expires in 30 minutes.")
        return {"ok":True}

    @api.post("/api/auth/recovery/confirm",dependencies=protected)
    def reset(body: ResetRequest,db=Depends(session)):
        rate_limit()
        token_owner(db,body.code,"reset")
        salt=secrets.token_hex(16)
        hashed=password_hash(body.password,salt)
        with db:
            owner=consume(db,body.code,"reset")
            db.execute("UPDATE accounts SET salt=?,password_hash=? WHERE id=?",(salt,hashed,owner))
            db.execute("DELETE FROM sessions WHERE owner=?",(owner,))
        return {"ok":True}

    @api.put("/api/auth/email-alerts",dependencies=protected)
    def email_alerts(body: AlertOptIn,user=Depends(current),db=Depends(session)):
        if body.enabled and (not mail_config() or not verified(db,user["id"])):
            raise HTTPException(422,"Verify your email and configure SMTP before enabling delivery.")
        with db:
            db.execute("""INSERT INTO email_alert_preferences VALUES (?,?)
                          ON CONFLICT(owner) DO UPDATE SET enabled=excluded.enabled""",
                       (user["id"],body.enabled))
        return {"email_alerts":body.enabled}

    def begin_google(request,db,owner=None):
        config=google_config()
        if not config:
            raise HTTPException(503,"Google sign-in has not been configured.")
        origin=configured_origin()
        if str(request.base_url).rstrip("/")!=origin:
            raise HTTPException(400,"Open RippleRisk at its configured origin before signing in.")
        rate_limit()
        state, verifier=secrets.token_urlsafe(32),secrets.token_urlsafe(48)
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        now=int(time.time())
        with db:
            db.execute("DELETE FROM google_flows WHERE expires<=?",(now,))
            db.execute("DELETE FROM google_link_flows WHERE expires<=?",(now,))
            if owner:
                from .accounts import COOKIE
                db.execute("INSERT INTO google_link_flows VALUES (?,?,?,?,?)",(digest(state),verifier,owner,digest(request.cookies.get(COOKIE,"")),now+600))
            else:
                db.execute("INSERT INTO google_flows VALUES (?,?,?)",(digest(state),verifier,now+600))
        args={"client_id":config[0],"redirect_uri":origin+"/api/auth/google/callback","response_type":"code",
              "scope":"openid email","state":state,"code_challenge":challenge,"code_challenge_method":"S256",
              "prompt":"select_account"}
        destination=GOOGLE_AUTHORIZE+"?"+urlencode(args)
        response=JSONResponse({"url":destination}) if owner else RedirectResponse(destination,status_code=303)
        response.set_cookie(OAUTH_COOKIE,state,max_age=600,httponly=True,samesite="lax",
                            secure=origin.startswith("https:"),path="/api/auth/google")
        return response

    @api.get("/api/auth/google/start")
    def google_start(request: Request,db=Depends(session)):
        return begin_google(request,db)

    @api.post("/api/auth/google/link",dependencies=protected)
    def google_link(request: Request,user=Depends(current),db=Depends(session)):
        if db.execute("SELECT 1 FROM google_identities WHERE owner=?",(user["id"],)).fetchone():
            raise HTTPException(409,"Google is already linked to this account.")
        return begin_google(request,db,user["id"])

    @api.get("/api/auth/google/callback")
    def google_callback(request: Request,code: str="",state: str="",db=Depends(session)):
        config=google_config()
        origin=configured_origin()
        if not config or str(request.base_url).rstrip("/")!=origin:
            raise HTTPException(503,"Google sign-in is unavailable at this address.")
        response=RedirectResponse("/#login?google=failed",status_code=303)
        response.delete_cookie(OAUTH_COOKIE,path="/api/auth/google")
        if not state or not hmac.compare_digest(state,request.cookies.get(OAUTH_COOKIE,"")):
            return response
        with db:
            link=db.execute("""DELETE FROM google_link_flows WHERE digest=? AND expires>?
                               RETURNING verifier,owner,session_digest""",(digest(state),int(time.time()))).fetchone()
            flow=link or db.execute("""DELETE FROM google_flows WHERE digest=? AND expires>?
                               RETURNING verifier""",(digest(state),int(time.time()))).fetchone()
        if link:
            response.headers["Location"]="/#profile?google_link=failed"
        if not flow or not code:
            return response
        try:
            profile=google_profile(*config,code,flow["verifier"],origin+"/api/auth/google/callback")
        except (requests.RequestException,KeyError,TypeError,ValueError):
            return response
        if not isinstance(profile,dict) or profile.get("email_verified") is not True:
            return response
        subject,email=profile.get("sub"),profile.get("email")
        if not isinstance(subject,str) or not subject or not isinstance(email,str) or not 1<=len(email)<=254:
            return response
        email=email.strip().lower()
        with db:
            db.execute("BEGIN IMMEDIATE")
            if link:
                account=db.execute("""SELECT a.id,a.email FROM sessions s JOIN accounts a ON a.id=s.owner
                                      WHERE s.digest=? AND s.owner=? AND s.expires>?""",
                                   (link["session_digest"],link["owner"],int(time.time()))).fetchone()
                if not account or account["email"]!=email:
                    return response
                existing=db.execute("SELECT owner FROM google_identities WHERE subject=? OR owner=?",(subject,account["id"])).fetchall()
                if existing:
                    return response
                db.execute("INSERT INTO google_identities VALUES (?,?)",(subject,account["id"]))
                db.execute("INSERT OR IGNORE INTO verified_emails VALUES (?)",(account["id"],))
                response.headers["Location"]="/#profile?google_link=success"
                return response
            row=db.execute("""SELECT a.id,a.email FROM accounts a JOIN google_identities g ON a.id=g.owner
                              WHERE g.subject=?""",(subject,)).fetchone()
            if row:
                user=dict(row)
            else:
                if db.execute("SELECT 1 FROM accounts WHERE email=?",(email,)).fetchone():
                    response.headers["Location"]="/#login?google=existing"
                    return response
                user={"id":uuid4().hex,"email":email}
                db.execute("INSERT INTO accounts VALUES (?,?,?,?)",(user["id"],email,secrets.token_hex(16),""))
                db.execute("INSERT INTO google_identities VALUES (?,?)",(subject,user["id"]))
                db.execute("INSERT INTO verified_emails VALUES (?)",(user["id"],))
        response.headers["Location"]="/#dashboard"
        issue(db,user,response,request)
        return response
