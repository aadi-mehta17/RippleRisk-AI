import tempfile
from unittest.mock import patch
import os
from pathlib import Path
import unittest
from fastapi.testclient import TestClient
from src.api import create_app
from src.storage import initialize,connect
from contextlib import closing


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder=tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.path=Path(folder.name)/"test.sqlite3"
        cls.client=cls.enterClassContext(TestClient(create_app(cls.path)))

    def find(self,term):
        return self.client.get("/api/stocks",params={"q":term}).json()["items"][0]

    def test_search(self):
        self.assertEqual(self.find("500325")["nse"],"RELIANCE")
        self.assertEqual(self.find("M&M")["nse"],"M&M")
        self.assertEqual(self.client.get("/api/stocks?limit=101").status_code,422)
        self.assertEqual(self.client.get("/api/stocks?simulation_only=true").json()["total"],218)
        self.assertEqual(self.client.get("/api/stocks").json()["total"],self.client.get("/api/data/coverage").json()["active"])

    def test_history(self):
        path="/api/stocks/"+self.find("TCS")["id"]+"/history"
        for venue in ("NSE","BSE","adjusted"):
            data=self.client.get(path,params={"series":venue}).json()
            self.assertGreater(len(data["points"]),0)
            self.assertEqual(data["adjusted"],venue=="adjusted")
        self.assertEqual(self.client.get("/api/stocks/bad-id").status_code,404)

    def test_portfolio_refresh(self):
        url="/api/portfolios"
        body={"name":"Demo","holdings":{self.find("TCS")["id"]:2000}}
        saved=self.client.post(url,json=body)
        self.assertEqual(saved.status_code,201)
        item=url+"/"+saved.json()["id"]
        with closing(connect(self.path)) as db, db:
            db.execute("UPDATE snapshot SET version='old'")
        initialize(self.path)
        self.assertIn(saved.json(),self.client.get(url).json())
        self.assertEqual(self.client.put(item,json=dict(body,name="Edited")).json()["name"],"Edited")
        self.assertEqual(self.client.delete(item).status_code,204)
        self.assertEqual(self.client.delete(item).status_code,404)

    def test_simulations(self):
        a,b=[self.find(t)["id"] for t in ("MARUTI","MOTHERSON")]
        body=dict(holdings={a:100000,b:100000},source=a,shock_pct=40,mode="production_cut")
        self.assertEqual(self.client.post("/api/simulate/shock",json=body).json()["loss"],12500)
        body.update(paths=100,days=5)
        result=self.client.post("/api/simulate/monte-carlo",json=body).json()
        self.assertEqual(result["stressed_percentiles"]["50"][0],187500)
        self.assertEqual(len(result["baseline_median"]),6)

    def test_invalid(self):
        self.assertEqual(self.client.post("/api/portfolios",json={"name":"bad","holdings":{"x":-10}}).status_code,422)
        k=self.find("20MICRONS")["id"]
        body=dict(holdings={k:1},source=k,shock_pct=2)
        self.assertEqual(self.client.post("/api/simulate/monte-carlo",json=body).status_code,422)
        self.assertEqual(self.client.post("/api/simulate/shock",json=body).json()["loss"],.02)

    def test_disclosure_api(self):
        payload={"source":"INE585B01010","holdings":{"INE872H01027":100000},"depth":2}
        response=self.client.post("/api/portfolio/connections",json=payload)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["linked_supplier_value"],100000)
        self.assertEqual(len(response.json()["holdings"][0]["paths"]),2)
        bse=self.client.post("/api/portfolio/connections",json={"source":"INE118Q01018","holdings":{"INE267A01025":10000},"depth":1})
        self.assertEqual(bse.status_code,200)
        self.assertEqual(bse.json()["linked_supplier_value"],10000)

    def test_research_and_risk(self):
        research=self.client.get("/api/models/research").json()
        self.assertEqual(research["selected"],min(research["mean_brier"],key=research["mean_brier"].get))
        a=self.find("MARUTI")["id"]
        payload=dict(source=a,holdings={a:10000},shock_pct=100,days=3,paths=100)
        result=self.client.post("/api/simulate/monte-carlo",json=payload).json()
        self.assertEqual(result["downside"]["stressed"]["worst_5_mean_loss_inr"],10000)

    def test_watchlist_roundtrip(self):
        k=self.find("RELIANCE")["id"]
        body={"name":"Example","ids":[k,k]}
        r=self.client.post("/api/watchlists",json=body)
        self.assertEqual(r.status_code,201)
        self.assertEqual(r.json()["ids"],[k])
        url="/api/watchlists/"+r.json()["id"]
        self.assertEqual(self.client.put(url,json=dict(body,name="New")).json()["name"],"New")
        self.assertEqual(self.client.delete(url).status_code,204)
        self.assertEqual(self.client.get("/api/watchlists").json(),[])
        self.assertEqual(self.client.post("/api/watchlists",json=dict(body,ids=["bad"])).status_code,422)

    def test_controlled_local_access(self):
        with patch.dict(os.environ,{"RIPPLERISK_API_TOKEN":"local-test"}):
            self.assertEqual(self.client.get("/api/health").status_code,401)
            self.assertEqual(self.client.get("/api/health",headers={"Authorization":"Bearer local-test"}).status_code,200)
        self.assertEqual(self.client.get("/api/health",headers={"Host":"untrusted.invalid"}).status_code,400)
        self.assertEqual(self.client.options("/api/portfolios",headers={"Origin":"https://untrusted.invalid","Access-Control-Request-Method":"POST"}).status_code,400)

    def test_screen(self):
        for venue,counts in self.client.get("/api/market/overview").json().items():
            self.assertEqual(sum(counts[k] for k in ["advances","declines","flat","missing"]),counts["traded"])
            result=self.client.get("/api/market/screener",params={"venue":venue,"limit":4}).json()
            self.assertEqual(len(result["items"]),4)
            self.assertEqual(result["total"],counts["traded"])

    def test_analytics_and_pdf(self):
        ids=[self.find(x)["id"] for x in ("TCS","ITC","MARUTI")]
        body={"holdings":dict.fromkeys(ids,100000),"cap":.5}
        result=self.client.post("/api/portfolio/analyze",json=body)
        self.assertEqual(result.status_code,200)
        self.assertAlmostEqual(sum(result.json()["comparison"]["min_variance"]["weights"].values()),1)
        self.assertEqual(self.client.post("/api/portfolio/analyze",json=dict(body,cap=.1)).status_code,422)
        report=self.client.post("/api/reports/portfolio",json=body)
        self.assertTrue(report.content.startswith(b"%PDF"))

    def test_explanation(self):
        k=self.find("ITC")["id"]
        self.assertTrue(self.client.get("/api/stocks/"+k+"/explanation").json()["experimental"])
        self.assertEqual(self.client.get("/api/models/multi-sector").json()["symbols"],218)

    def test_feeds(self):
        result=self.client.get("/api/market/news?limit=4").json()
        self.assertLessEqual(len(result["items"]),4)
        self.assertTrue(all(r["isin"] and r["url"].startswith("https://") for r in result["items"]))

    def test_filing_cutoff_and_literal_search(self):
        import pandas as pd
        isin=self.find("INFY")["id"]
        with closing(connect(self.path)) as db:
            dates=[r[0] for r in db.execute("SELECT DISTINCT day FROM prices WHERE exchange='NSE' ORDER BY day DESC LIMIT 3")][::-1]
            prices=dict(db.execute("SELECT day,close FROM prices WHERE exchange='NSE' AND isin=? AND day IN (?,?,?)",(isin,*dates)))
        filing=dict(venue="NSE",company="Infosys",isin=isin,excerpt="Contract [signed]",event="New business",tone="Favourable",url="https://www.nseindia.com/")
        data=pd.DataFrame([dict(filing,date=dates[1]+"T14:00:00"),dict(filing,date=dates[1]+"T16:00:00"),dict(filing,date=dates[2]+"T16:00:00")])
        with patch("src.routes.news",return_value=data):
            result=self.client.get("/api/market/news",params={"q":"[signed]"}).json()
            self.assertEqual(result["total"],3)
        before,after,pending=[r["observed_change"] for r in result["items"]]
        self.assertEqual((before["from"],before["to"]),(dates[0],dates[1]))
        self.assertAlmostEqual(before["return"],prices[dates[1]]/prices[dates[0]]-1)
        self.assertEqual((after["from"],after["to"]),(dates[1],dates[2]))
        self.assertIsNone(pending)

    def test_concurrent_dashboard_loads(self):
        from concurrent.futures import ThreadPoolExecutor
        paths=["/api/portfolios","/api/watchlists","/api/stocks?limit=2","/api/data/coverage"]*5
        with ThreadPoolExecutor(5) as workers:
            results=list(workers.map(self.client.get,paths))
        self.assertEqual([r.status_code for r in results],[200]*len(paths))
