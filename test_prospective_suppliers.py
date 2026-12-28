import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from src.prospective_suppliers import observe, freeze, connect, score, quote_symbol


class ProspectiveTests(unittest.TestCase):
    def test_quote_symbol_uses_yahoo_india_suffix(self):
        self.assertEqual(quote_symbol("M&M"), "M&M.NS")
        self.assertEqual(quote_symbol("^CNXAUTO"), "^CNXAUTO")
        self.assertEqual(quote_symbol("BAJAJ-AUTO.NS"), "BAJAJ-AUTO.NS")

    def test_bootstrap_and_new_records_are_idempotent(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"ledger.db"
            first={"customer":"A","supplier":"B","segment":"Automotive","url":"https://example.test/old"}
            second={**first,"url":"https://example.test/new"}
            with patch("src.prospective_suppliers.disclosed_links",return_value=[first]):
                observe(path)
                freeze(path)
            with patch("src.prospective_suppliers.disclosed_links",return_value=[first,second]):
                observe(path)
                freeze(path)
                observe(path)
                freeze(path)
            with connect(path) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM forecasts").fetchone()[0],1)
                with self.assertRaises(Exception):
                    db.execute("UPDATE forecasts SET probability=0")

    def test_full_horizon_and_missing_prices(self):
        dates=pd.bdate_range("2027-01-04",periods=21).strftime("%Y-%m-%d")
        series=pd.Series(100.0,index=dates)
        frozen="2027-01-01T10:00:00+00:00"
        self.assertIsNone(score(series.iloc[:-1],series.iloc[:-1],frozen))
        result=score(series,series,frozen)
        self.assertEqual(result[2],0)
        series.iloc[3]=float("nan")
        self.assertIsNone(score(series,pd.Series(100.,index=dates),frozen))
