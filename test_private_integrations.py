from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit
import re

from fastapi.testclient import TestClient
from src.accounts import ATTEMPTS, initialize_accounts
from src.api import create_app
from src.corporate_actions import read_export
from src.email_alerts import deliver
from src.private_providers import normalize_quotes
from src.kotak_quotes import cached_history, historical_candles, kotak_snapshot
from src.storage import connect

ORIGIN="http://127.0.0.1:5173"
HEADERS={"Origin":ORIGIN}


class DeliveryTests(TestCase):
    def test_completed_history_cache_survives_restart(self):
        with TemporaryDirectory() as root:
            path=Path(root)/"history.sqlite3"
            day=date(2026,12,23)
            key=("NSE","INE009A01021",day,day)
            item={"day":day.isoformat(),"open":10,"high":12,"low":9,"close":11,"volume":100}
            self.assertIsNone(cached_history(path,key))
            cached_history(path,key,{day:item})
            self.assertEqual(cached_history(path,key),{day:item})
            self.assertIsNone(cached_history(path,("BSE",*key[1:])))
    def test_kotak_batches_and_daily_history_validation(self):
        keys = tuple(f"NSE_EQ|IN{i:010d}" for i in range(81))
        symbols = {key.split("|",1)[1]: str(i + 100) for i, key in enumerate(keys)}
        with patch("src.kotak_quotes.instrument_map", return_value=symbols), patch("src.kotak_quotes.market_get", return_value=[]) as get:
            self.assertEqual(kotak_snapshot(keys, "mock-token"), [])
            self.assertEqual(get.call_count, 3)
        first = Mock()
        first.json.return_value = {"status":"SUCCESS", "data":{"candles":[
            ["2026-02-01T00:00:00+0530", 10, 12, 9, 11, 100],
            ["2026-02-02T00:00:00+0530", 10, 8, 9, 11, 100],
        ]}}
        second = Mock()
        second.status_code = 200
        first.status_code = 200
        second.json.return_value = {"status":"SUCCESS", "data":{"candles":[
            ["2026-01-01T00:00:00+0530", 12, 15, 10, 14, 200],
        ]}}
        with patch("src.kotak_quotes.HISTORY_CACHE", {}), patch("src.kotak_quotes.instrument_map", return_value={"INE009A01021":"1594"}), patch("src.kotak_quotes.requests.get", side_effect=[first,second]) as get:
            history = historical_candles("NSE", "INE009A01021", date(2026,1,1), date(2026,4,10), "mock-token")
            self.assertTrue(history["complete"])
            self.assertEqual([row["day"] for row in history["items"]], ["2026-01-01", "2026-02-01"])
            self.assertEqual(get.call_count,2)

    def test_account_provider_roundtrip(self):
        ATTEMPTS.clear()
        self.addCleanup(ATTEMPTS.clear)
        with TemporaryDirectory() as root:
            app=create_app(Path(root)/"account.sqlite3",accounts=True)
            with TestClient(app,base_url=ORIGIN) as client, patch.dict("os.environ",{
                "RR_APP_ORIGIN":ORIGIN,"RR_GOOGLE_CLIENT_ID":"test-client","RR_GOOGLE_CLIENT_SECRET":"test-secret",
                "RR_SMTP_HOST":"smtp.example.test","RR_SMTP_SENDER":"sender@example.test"
            }), patch("src.account_delivery.Mail.send") as send:
                auth="/api/auth/"
                post=lambda route,body: client.post(auth+route,json=body,headers=HEADERS)
                original={"email":"local@example.test","password":"FirstPassword2026"}
                self.assertEqual(post("register",original).status_code,200)
                self.assertEqual(client.put(auth+"email-alerts",json={"enabled":True},headers=HEADERS).status_code,422)
                self.assertEqual(post("verification",{}).status_code,200)
                code=re.search(r"verify=([\w-]+)",send.call_args.args[-1]).group(1)
                self.assertEqual(post("verification/confirm",{"code":code}).status_code,200)
                self.assertEqual(post("verification/confirm",{"code":code}).status_code,400)
                self.assertTrue(client.put(auth+"email-alerts",json={"enabled":True},headers=HEADERS).json()["email_alerts"])
                self.assertEqual(post("recovery",{"email":"unknown@example.test"}).json(),{"ok":True})
                self.assertEqual(send.call_count,1)
                self.assertEqual(post("recovery",{"email":original["email"]}).json(),{"ok":True})
                code=re.search(r"reset=([\w-]+)",send.call_args.args[-1]).group(1)
                replacement={"code":code,"password":"SecondPassword2026"}
                self.assertEqual(post("recovery/confirm",replacement).status_code,200)
                self.assertEqual(client.get(auth+"me").status_code,401)
                self.assertEqual(post("recovery/confirm",replacement).status_code,400)
                self.assertEqual(post("login",original).status_code,401)
                self.assertEqual(post("login",dict(original,password=replacement["password"])).status_code,200)

                self.assertEqual(client.post(auth+"google/link",json={}).status_code,403)
                link=post("google/link",{})
                self.assertEqual(link.status_code,200)
                link_state=parse_qs(urlsplit(link.json()["url"]).query)["state"][0]
                callback=auth+"google/callback"
                with patch("src.account_delivery.google_profile",return_value={"email_verified":True,"email":"different@example.test","sub":"wrong-subject"}):
                    bad=client.get(callback,params={"state":link_state,"code":"code"},follow_redirects=False)
                    self.assertIn("google_link=failed",bad.headers["location"])
                self.assertFalse(client.get(auth+"delivery").json()["google_linked"])
                ATTEMPTS.clear()
                abandoned=post("google/link",{})
                abandoned_state=parse_qs(urlsplit(abandoned.json()["url"]).query)["state"][0]
                post("logout",{})
                with patch("src.account_delivery.google_profile",return_value={"email_verified":True,"email":original["email"],"sub":"abandoned-subject"}):
                    bad=client.get(callback,params={"state":abandoned_state,"code":"code"},follow_redirects=False)
                    self.assertIn("google_link=failed",bad.headers["location"])
                self.assertEqual(post("login",dict(original,password=replacement["password"])).status_code,200)
                self.assertFalse(client.get(auth+"delivery").json()["google_linked"])
                link=post("google/link",{})
                link_state=parse_qs(urlsplit(link.json()["url"]).query)["state"][0]
                owner=client.get(auth+"me").json()["id"]
                with patch("src.account_delivery.google_profile",return_value={"email_verified":True,"email":original["email"],"sub":"linked-subject"}):
                    good=client.get(callback,params={"state":link_state,"code":"code"},follow_redirects=False)
                    self.assertIn("google_link=success",good.headers["location"])
                    self.assertTrue(client.get(auth+"delivery").json()["google_linked"])
                    post("logout",{})
                    start=client.get(auth+"google/start",follow_redirects=False)
                    state=parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
                    client.get(callback,params={"state":state,"code":"code"},follow_redirects=False)
                    self.assertEqual(client.get(auth+"me").json()["id"],owner)

                post("logout",{})
                start=client.get(auth+"google/start",follow_redirects=False)
                args=parse_qs(urlsplit(start.headers["location"]).query)
                state=args["state"][0]
                self.assertEqual(args["code_challenge_method"],["S256"])
                with patch("src.account_delivery.google_profile",return_value={
                    "email_verified":True,"email":"google@example.test","sub":"google-subject"
                }) as userinfo:
                    callback=auth+"google/callback"
                    bad=client.get(callback,params={"state":"incorrect","code":"code"},follow_redirects=False)
                    self.assertIn("google=failed",bad.headers["location"])
                    userinfo.assert_not_called()
                    start=client.get(auth+"google/start",follow_redirects=False)
                    state=parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
                    good=client.get(callback,params={"state":state,"code":"code"},follow_redirects=False)
                    self.assertEqual(good.headers["location"],"/#dashboard")
                    self.assertEqual(client.get(auth+"me").json()["email"],"google@example.test")
                    replay=client.get(callback,params={"state":state,"code":"code"},follow_redirects=False)
                    self.assertIn("google=failed",replay.headers["location"])
                    userinfo.assert_called_once()

    def test_opt_in_delivery_deduplicates_saved_thresholds(self):
        with TemporaryDirectory() as root:
            path=Path(root)/"alerts.sqlite3"
            initialize_accounts(path)
            with closing(connect(path)) as db, db:
                db.execute("INSERT INTO email_alert_preferences VALUES ('alice',1)")
                preferences=[{"id":"alice","email":"alice@example.test","body":
                    '{"watchlists":[{"symbols":["INE002A01018"],"alerts":{"INE002A01018":{"direction":"above","target":100}}}]}'}]
                snapshot={"items":[{"isin":"INE002A01018","nse":"TEST","quotes":{"NSE":{"price":110}}}],
                          "coverage":{"venue_end":{"NSE":"2026-12-23"}}}
                mail=Mock()
                self.assertEqual(deliver(db,preferences,snapshot,mail)["pending"],1)
                mail.send.assert_not_called()
                self.assertEqual(deliver(db,preferences,snapshot,mail,True)["delivered"],1)
                self.assertEqual(deliver(db,preferences,snapshot,mail,True)["delivered"],0)
                mail.send.assert_called_once()

    def test_quotes_and_calendar_keep_source_identity(self):
        isin="INE002A01018"
        requested="NSE_EQ|"+isin
        payload={"status":"success","data":{"right":{"instrument_token":requested,"last_price":42,
                 "last_trade_time":"1697624972130"},"unrequested":{"instrument_token":"NSE_EQ|OTHER","last_price":500}}}
        result=normalize_quotes(payload,(requested,))
        self.assertEqual([r["key"] for r in result],[requested])
        self.assertTrue(result[0]["traded_at"].endswith("+00:00"))
        with TemporaryDirectory() as root:
            directory=Path(root)/"directory.csv"
            directory.write_text("ISIN,NSE,BSE\n"+isin+",RELIANCE,500325\n",encoding="utf8")
            source=Path(root)/"calendar.csv"
            source.write_text("Symbol,EX-DATE,Purpose,ISIN\nRELIANCE,15-Dec-2026,Cash dividend,"+isin+
                              "\nUNKNOWN,18-Dec-2026,Split,INE467B01029\n",encoding="utf8")
            actions,summary=read_export(source,"NSE",directory=directory)
            self.assertEqual(summary,{"accepted":1,"unmatched":1,"invalid":0})
            self.assertEqual(actions[0]["ex_date"],"2026-12-15")
