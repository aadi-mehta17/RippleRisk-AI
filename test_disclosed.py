import unittest
import pandas as pd
from src.disclosed import DATA, disclosed_links, neighborhood
from src.knowledge_graph import build_graph


class DisclosureTests(unittest.TestCase):
    def test_sources(self):
        directory=pd.read_csv(DATA/"directory.csv",keep_default_na=False)
        symbols=set(directory.NSE)|set(directory.loc[directory.NSE.eq("") & directory.BSE.ne(""),"ISIN"])
        for row in disclosed_links():
            self.assertTrue({row["supplier"],row["customer"]}<=symbols)
            self.assertTrue(row["url"].startswith("https://"))
            if row["page"] is not None:
                self.assertTrue(row["url"].endswith(f"#page={row['page']}"))
            else:
                self.assertIsNone(row["share"])

    def test_levels(self):
        self.assertFalse(any(r["customer"]=="LUMAXIND" for r in neighborhood("MARUTI")))
        self.assertTrue(any(r["customer"]=="LUMAXIND" for r in neighborhood("MARUTI",2)))
        self.assertEqual(neighborhood("UNKNOWN"),[])

    def test_weights(self):
        shares={r["supplier"]:r["share"] for r in neighborhood("MARUTI")}
        self.assertIsNone(shares["GABRIEL"])
        self.assertEqual(shares["LUMAXTECH"],0.1)
        self.assertNotIn("LUMAXTECH",build_graph())

    def test_multiple_routes_once(self):
        from src.disclosed import trace_portfolio
        r=trace_portfolio("MARUTI",{"LUMAXTECH":100,"MARUTI":50,"NTPC":60,"UNKNOWN":20})
        self.assertEqual(len(r["holdings"][0]["paths"]),2)
        self.assertEqual(r["linked_supplier_value"],100)
        self.assertEqual(r["totals"]["source"],50)
        self.assertEqual(r["totals"]["outside_sample"],20)
        self.assertEqual(r["totals"]["no_path_found"],60)

    def test_direction(self):
        from src.disclosed import trace_portfolio
        self.assertEqual(trace_portfolio("SBIN",{"TCS":100})["linked_supplier_value"],100)
        self.assertEqual(trace_portfolio("TCS",{"SBIN":100})["linked_supplier_value"],0)
        self.assertEqual(trace_portfolio("NTPC",{"BHEL":100})["linked_supplier_value"],100)
