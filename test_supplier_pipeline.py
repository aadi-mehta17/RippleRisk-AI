"""Exercise discovery through a frozen event forecast and a scored outcome."""
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from src.prospective_suppliers import connect, observe, evaluate, IST
from src.supplier_discovery import ingest, freeze_events


class SupplierPipelineTests(unittest.TestCase):
    def test_event_to_score_without_live_market_requests(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ledger.db"
            link = {"customer": "AUTO", "supplier": "PART", "segment": "Automotive", "url": "https://example.test/link"}
            with patch("src.prospective_suppliers.disclosed_links", return_value=[link]):
                observe(path)
            directory = pd.DataFrame([{"ISIN": "ID", "NSE": "AUTO"}])
            ingest([pd.DataFrame(columns=["url", "excerpt", "isin", "date"])], directory, path)
            ingest([pd.DataFrame([{"url": "https://example.test/event", "excerpt": "Temporary shutdown of plant",
                "isin": "ID", "date": datetime.now(IST).replace(tzinfo=None).isoformat()}])], directory, path)
            freeze_events(path)
            with connect(path) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM forecasts").fetchone()[0], 1)
                # Synthetic clock boundary only: real forecasts remain immutable.
                frozen = db.execute("SELECT frozen FROM forecasts").fetchone()[0]
            start = pd.Timestamp(frozen).tz_convert(IST).normalize().tz_localize(None) + pd.offsets.BDay(1)
            dates = pd.bdate_range(start, periods=21)
            data = pd.DataFrame({("Close", "PART.NS"): [100.] * 20 + [90.],
                                 ("Close", "^CNXAUTO"): [100.] * 21}, index=dates)
            with patch("yfinance.download", return_value=data):
                # Force the evaluator's current day beyond the synthetic window.
                with patch("src.prospective_suppliers.datetime") as clock:
                    clock.fromisoformat.side_effect = datetime.fromisoformat
                    clock.now.return_value = datetime(2035, 1, 1, tzinfo=IST)
                    evaluate(path)
                    evaluate(path)
            with connect(path) as db:
                row = db.execute("SELECT outcome, excess FROM results").fetchone()
                self.assertEqual(row["outcome"], 1)
                self.assertAlmostEqual(row["excess"], -.1)
                self.assertEqual(db.execute("SELECT count(*) FROM results").fetchone()[0], 1)
