import unittest
import json
import pandas as pd
from src.disclosed import neighborhood,trace_portfolio
from src.ensemble import INPUT,ROOT,enrich,EXTRA


class ExpansionTests(unittest.TestCase):
    def test_project_boundary(self):
        self.assertFalse(any(r["supplier"]=="TEJASNET" for r in neighborhood("SBIN",2)))
        self.assertEqual(trace_portfolio("SBIN",{"TEJASNET":200})["linked_supplier_value"],0)
        self.assertEqual(trace_portfolio("TCS",{"TEJASNET":200})["linked_supplier_value"],200)

    def test_sales_denominator(self):
        shares={r["supplier"]:r["share"] for r in neighborhood("BAJAJ-AUTO")}
        self.assertEqual(shares["ENDURANCE"],.389)
        self.assertIsNone(next(r["share"] for r in neighborhood("MARUTI") if r["supplier"]=="SUBROS"))

    def test_sector_filter(self):
        rows=neighborhood(segment="Defence")
        self.assertEqual({r["customer"] for r in rows},{"HAL","MAZDOCK"})

    def test_new_features_use_past_only(self):
        data=pd.read_csv(INPUT,index_col=0,parse_dates=True)
        before=enrich(data)
        cutoff=pd.Timestamp("2024-09-30")
        data.loc[data.index>cutoff,"MARUTI"]*=1.15
        after=enrich(data)
        pd.testing.assert_frame_equal(before.loc[:cutoff,EXTRA],after.loc[:cutoff,EXTRA])

    def test_predictions(self):
        report=json.loads((ROOT/"models/ensemble.json").read_text())
        df=pd.read_csv(ROOT/"models/ensemble_predictions.csv")
        self.assertEqual(len(df),report["rows"])
        self.assertTrue((df.Date.str[:4]==df.end.str[:4]).all())
        self.assertFalse(df.duplicated(["Date","company"]).any())
        for name in report["pooled"]:
            self.assertTrue(df[name].between(0,1).all())
            self.assertAlmostEqual(((df[name]-df.actual)**2).mean(),report["pooled"][name]["brier"])
