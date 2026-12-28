import tempfile
import unittest
from pathlib import Path
from datetime import datetime,timezone
from unittest.mock import patch
import pandas as pd
from src.supplier_discovery import ingest,freeze_events
from src.prospective_suppliers import connect,observe,IST

class DiscoveryTests(unittest.TestCase):
    def test_event_is_frozen_once_and_old_feed_is_inventory(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"test.db"
            link={"customer":"AUTO","supplier":"PART","segment":"Automotive","url":"https://example.test/report"}
            with patch("src.prospective_suppliers.disclosed_links",return_value=[link]):
                observe(path)
            directory=pd.DataFrame([{"ISIN":"ID","NSE":"AUTO"}])
            columns=["url","excerpt","isin","date"]
            ingest([pd.DataFrame(columns=columns)],directory,path)
            row={"url":"https://example.test/event","excerpt":"Temporary shutdown of plant",
                 "isin":"ID","date":datetime.now(IST).replace(tzinfo=None).isoformat()}
            ingest([pd.DataFrame([row])],directory,path)
            freeze_events(path)
            freeze_events(path)
            with connect(path) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM event_forecasts").fetchone()[0],1)
                self.assertEqual(db.execute("SELECT count(*) FROM forecasts").fetchone()[0],1)
            row["url"]+="2"
            row["excerpt"]="No temporary shutdown"
            ingest([pd.DataFrame([row])],directory,path)
            freeze_events(path)
            with connect(path) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM forecasts").fetchone()[0],1)
