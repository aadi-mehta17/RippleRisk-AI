"""Integration tests for the Figma build against an isolated snapshot."""
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from fastapi.testclient import TestClient
from src import web
from src.storage import initialize


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=cls.enterClassContext(TemporaryDirectory())
        path=Path(tmp)/"web.sqlite3"
        initialize(path)
        cls.enterClassContext(patch.object(web,"DB",path))
        web.catalog.cache_clear()
        cls.addClassCleanup(web.catalog.cache_clear)
        cls.data=json.loads(web.catalog("isolated"))

    def test_directory(self):
        c=self.data["coverage"]
        rows=self.data["items"]
        self.assertEqual(len(set(s["id"] for s in rows)),c["active"])
        self.assertEqual(sum(bool(s["quotes"]) for s in rows),c["quoted_equities"])
        self.assertEqual(sum(s["last_trade"] == c["end"] for s in rows), c["latest_session"])
        for r in rows:
            self.assertTrue(r["exchanges"])
            for v,q in r["quotes"].items():
                self.assertIn(v,r["exchanges"])
                self.assertEqual(q["trend"][-1],q["price"])
                if q["raw_volatility60"] is not None:
                    self.assertGreaterEqual(q["raw_volatility60"],0)
                    self.assertGreaterEqual(q["raw_drawdown60"],0)
                    self.assertLessEqual(q["raw_drawdown60"],1)
        infy=next(r for r in rows if r["nse"]=="INFY")
        self.assertIsNotNone(infy["quotes"]["NSE"]["raw_volatility60"])

    def test_prospective_supplier_status(self):
        from src import prospective_suppliers
        with TemporaryDirectory() as folder, patch.object(prospective_suppliers, "DB", Path(folder)/"fresh.db"):
            body = web.prospective_supplier_status()
            self.assertEqual(body["counts"]["observations"], 0)
        self.assertEqual(set(body["counts"]), {"observations", "forecasts", "results"})
        self.assertEqual(set(body["discovery"]), {"filing_discovery", "disruption_events", "event_forecasts"})

    def test_rag_status(self):
        from src import supplier_documents
        with TemporaryDirectory() as folder, patch.object(supplier_documents, "INDEX", Path(folder)/"missing.json"):
            self.assertEqual(web.rag_status(), {"available": False, "passages": 0, "backend": "unavailable"})

    def test_portfolio_history(self):
        ids=[s["id"] for s in self.data["items"] if s["simulation"] and s["quotes"]]
        result=web.history(web.Allocation(holdings={ids[0]:10000,ids[1]:25000}))
        self.assertEqual(result["points"][-1],dict(day=self.data["coverage"]["end"],close=35000))

    def test_missing_price(self):
        key=next(s["id"] for s in self.data["items"] if not s["quotes"])
        self.assertFalse(web.history(web.Allocation(holdings={key:10000}))["points"])
