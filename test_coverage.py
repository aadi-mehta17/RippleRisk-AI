import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, date
import pandas as pd
from src.auto_refresh import due_day
from src.daily import DATA, parse
from src.market_quality import quote_coverage


class CoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = pd.read_csv(DATA/"directory.csv", keep_default_na=False, dtype=str)
        cls.stats = json.loads((DATA/"coverage.json").read_text())
        cls.p = pd.read_parquet(DATA/"closes.parquet")

    def test_active_sources(self):
        d = self.d
        active = d[(d.Active=="True") & d.Type.isin(["Company security","Alternate equity"])]
        self.assertEqual(len(active), self.stats["active"])
        self.assertEqual(active.Sector.ne("Unclassified").sum(), self.stats["classified"])
        self.assertTrue(active.SectorSource.ne("").all())
        self.assertFalse(active.NSE.str.endswith("-RE").any())
        self.assertTrue(active[active.SectorSource.str.startswith("Business")].Evidence.str.startswith("https://").all())

    def test_duplicate_and_invalid_closes(self):
        self.assertFalse(self.p.duplicated(["ISIN","TradDt","Exchange"]).any())
        self.assertTrue(self.p.ClsPric.gt(0).all())
        self.assertTrue(self.p.TtlTradgVol.gt(0).all())
        self.assertEqual(set(self.p.Exchange),{"NSE","BSE"})

    def test_missing_data_is_not_filled(self):
        count=self.p.groupby("ISIN").TradDt.nunique()
        actual=self.d.ISIN.map(count).fillna(0).astype(int)
        self.assertTrue(actual.equals(self.d.PriceDays.astype(int)))
        self.assertTrue(self.d[actual.eq(0)].LastTrade.eq("").all())

    def test_invalid_response_rejected(self):
        with self.assertRaises(ValueError):
            parse(b"<html>No file</html>","BSE",date.today())

    def test_market_cutoff(self):
        self.assertEqual(due_day(datetime(2026,12,23,18,59)),date(2026,12,22))
        self.assertEqual(due_day(datetime(2026,12,23,19)),date(2026,12,23))

    def test_quote_dates_and_review_records(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/"quotes.csv"
            path.write_text("venue,isin,company,status,price,last_update\n"
                "NSE,A,First,quote,10,2026-12-23T20:00:00+00:00\n"
                "NSE,B,Second,quote,20,2026-12-23T08:00:00+00:00\n"
                "NSE,C,Third,quote,30,\n"
                "NSE,D,Fourth,no positive quote returned,,\n",encoding="utf-8")
            report=quote_coverage(path)
        nse=report["venues"]["NSE"]
        self.assertEqual(nse["latest_quote_date"],"2026-12-24")
        self.assertEqual((nse["latest_date_quotes"],nse["undated_quotes"],nse["quotes"]),(1,1,3))
        self.assertEqual(report["issues"][0]["isin"],"D")

    def test_bse_sector_requires_exact_identifier(self):
        from src.bse_sectors import verified_record
        payload={"ISIN":"INE0KA601012","SecurityCode":"543453","Sector":"Fast Moving Consumer Goods","Industry":"Stationary"}
        evidence="https://api.bseindia.com/BseIndiaAPI/api/ComHeadernew/w"
        self.assertEqual(verified_record(payload,"INE0KA601012","543453",evidence)["Sector"],"Fast Moving Consumer Goods")
        self.assertIsNone(verified_record(payload,"INE0KA601012","123456",evidence))
        self.assertIsNone(verified_record(payload,"INE000000000","543453",evidence))
        self.assertIsNone(verified_record(dict(payload,Sector="-"),"INE0KA601012","543453",evidence))

    def test_numbered_rights_are_excluded_without_matching_ordinary_symbols(self):
        from src.directory import rights_entitlements
        frame=pd.DataFrame({"NSE":["CAMLIN-RE1","TEST-RE2","ALPHA-REITS","", "", "OLD / TEST-RE3", "TEST-REAL"],
                            "BSE_ID":["", "", "", "RIGHTS-RE1", "PLAIN-RE1", "", ""],
                            "BSE_group":["", "", "", "R", "A", "", ""]})
        self.assertEqual(rights_entitlements(frame).tolist(),[True,True,False,True,False,True,False])

    def test_issuer_review_preserves_existing_verified_sector_and_checks_identity(self):
        from src.coverage import apply_issuer_reviews
        with TemporaryDirectory() as folder:
            path=Path(folder)/"review.csv"
            path.write_text("ISIN,Company,Sector,Industry,Evidence,Period\n"
                "A,Alpha Limited,Textiles,Fabrics,https://issuer.test/a,FY2025\n"
                "B,Wrong Company,Textiles,Fabrics,https://issuer.test/b,FY2025\n"
                "C,Gamma Ltd,Textiles,Fabrics,https://issuer.test/c,FY2025\n")
            frame=pd.DataFrame({"ISIN":["A","B","C"],"Company":["Alpha Ltd","Beta Ltd","Gamma Ltd"],
                "Sector":["Unclassified","Unclassified","Healthcare"],"Industry":["","","Verified"],
                "SectorSource":["Pending","Pending","NSE Indices · ISIN"],"Evidence":["","","https://exchange.test/c"]})
            self.assertEqual(apply_issuer_reviews(frame,path),1)
            self.assertEqual(frame.Sector.tolist(),["Textiles","Unclassified","Healthcare"])
            self.assertEqual(frame.Evidence.iloc[2],"https://exchange.test/c")
