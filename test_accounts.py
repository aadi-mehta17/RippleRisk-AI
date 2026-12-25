import tempfile
from pathlib import Path
import unittest
from fastapi.testclient import TestClient
from src.api import create_app
from src.accounts import ATTEMPTS


class AccountTests(unittest.TestCase):
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            with TestClient(create_app(Path(folder)/"test.sqlite3",accounts=True)) as a:
                app=a.app
                b=TestClient(app)
                headers={"Origin":"http://testserver"}
                body={"email":"alice@example.test","password":"LongExamplePassword1"}
                ATTEMPTS.clear()
                self.assertEqual(a.get("/api/portfolios").status_code,401)
                self.assertEqual(a.post("/api/auth/register",json=body).status_code,403)
                invalid=a.post("/api/auth/login",json=dict(body,password="short-value"),headers=headers)
                self.assertEqual(invalid.status_code,422)
                self.assertNotIn("short-value",invalid.text)
                r=a.post("/api/auth/register",json=body,headers=headers)
                self.assertEqual(r.status_code,200,r.text)
                self.assertIn("HttpOnly",r.headers["set-cookie"])
                isin=a.get("/api/stocks?limit=1").json()["items"][0]["id"]
                portfolio={"name":"Alice holdings","holdings":{isin:10000}}
                saved=a.post("/api/portfolios",json=portfolio,headers=headers)
                self.assertEqual(saved.status_code,201,saved.text)
                url="/api/portfolios/"+saved.json()["id"]
                lst={"name":"Alice list","ids":[isin]}
                watch=a.post("/api/watchlists",json=lst,headers=headers)
                self.assertEqual(watch.status_code,201,watch.text)
                watchurl="/api/watchlists/"+watch.json()["id"]
                self.assertEqual(b.post("/api/auth/register",json=dict(body,email="bob@example.test"),headers=headers).status_code,200)
                for resource in ("portfolios","watchlists"):
                    self.assertEqual(b.get("/api/"+resource).json(),[])
                for target,payload in [(url,portfolio),(watchurl,lst)]:
                    self.assertEqual(b.get(target).status_code,404)
                    self.assertEqual(b.put(target,json=payload,headers=headers).status_code,404)
                    self.assertEqual(b.delete(target,headers=headers).status_code,404)
                self.assertEqual(a.post("/api/auth/logout",headers=headers).status_code,200)
                self.assertEqual(a.get(url).status_code,401)
                self.assertEqual(a.post("/api/auth/login",json=dict(body,password="WrongPassword123"),headers=headers).status_code,401)
                self.assertEqual(a.post("/api/auth/login",json=body,headers=headers).status_code,200)
                self.assertEqual(a.get(url).json()["name"],portfolio["name"])
                self.assertEqual(a.get(watchurl).json()["name"],lst["name"])
                workspace_url="/api/auth/workspace"
                owner=a.get("/api/auth/me").json()["id"]
                workspace={"owner":owner,"revision":0,"profile":"Alice","dark":True,
                           "format":"CSV","enabledAlerts":{"high":True,"watch":False,"info":True},
                           "portfolios":[{"id":"core","name":"My portfolio","holdings":[{"id":"VYRA","shares":2}]}],
                           "watchlists":[{"id":"market","name":"My watchlist","symbols":["VYRA"],"alerts":{}}]}
                self.assertEqual(a.put(workspace_url,json=workspace).status_code,403)
                self.assertEqual(a.put(workspace_url,json=workspace,headers=headers).json(),{"revision":1})
                self.assertEqual(a.put(workspace_url,json=workspace,headers=headers).status_code,409)
                self.assertIsNone(b.get(workspace_url).json()["state"])
                self.assertEqual(b.put(workspace_url,json=workspace,headers=headers).status_code,409)
                payload=a.get(workspace_url).json()
                self.assertEqual(payload["owner"],owner)
                self.assertEqual(payload["state"]["portfolios"],workspace["portfolios"])
                self.assertEqual(payload["state"]["watchlists"],workspace["watchlists"])
                self.assertTrue(payload["state"]["dark"])
                exchange=dict(workspace["portfolios"][0],market="exchange",holdings=[{"id":isin,"shares":8}])
                self.assertEqual(a.put(workspace_url,json=dict(workspace,revision=1,portfolios=[exchange]),headers=headers).json(),{"revision":2})
                self.assertEqual(a.get(workspace_url).json()["state"]["portfolios"],[exchange])
                self.assertEqual(a.put(workspace_url,json=dict(workspace,revision=2),headers=headers).json(),{"revision":3})
                b.close()
