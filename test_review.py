import unittest
import numpy as np
import pandas as pd
from src.research import build,INPUT,SETS
from src.simulation import compare_paths,downside,simulate
from src.refresh import guard
from src.disclosed import trace_portfolio


class ReviewTests(unittest.TestCase):
    def test_day_zero_drawdown(self):
        p=compare_paths(np.full((100,3),100.),np.full((100,3),80.))
        self.assertEqual(p["baseline"]["loss_frequency"],0)
        self.assertAlmostEqual(p["stressed"]["median_max_drawdown"],.2)
        self.assertEqual(p["stressed"]["worst_5_mean_loss_inr"],20)

    def test_fractional_tail(self):
        paths=np.full((101,2),100.)
        paths[:5,1]=0
        self.assertEqual(downside(paths,100)["worst_5_mean_loss_inr"],round(500/5.05,2))

    def test_unpriced_holding(self):
        with self.assertRaises(ValueError):
            simulate(pd.DataFrame({"A":range(1,11)}),pd.Series({"A":100,"B":20}),pd.Series({"A":0}))

    def test_missing_venue(self):
        d={"sessions":{"NSE":50},"active":5500,"classified":5500}
        with self.assertRaises(ValueError):
            guard(d,None)

    def test_venue_regression(self):
        d={"sessions":{"NSE":50,"BSE":50},"active":5500,"classified":5500,
           "end":"2026-10-01","venue_end":{"NSE":"2026-10-01","BSE":"2026-10-01"}}
        with self.assertRaises(ValueError):
            guard(dict(d,sessions={"NSE":60,"BSE":49}),d)

    def test_shared_customers(self):
        r=trace_portfolio("MARUTI",{"LUMAXTECH":200,"GABRIEL":400})
        shared={s["customer"]:s["holding_value"] for s in r["shared_customers"]}
        self.assertEqual(shared["MARUTI"],600)
        self.assertEqual(r["linked_supplier_value"],600)

    def test_no_future_features(self):
        p=pd.read_csv(INPUT,index_col=0,parse_dates=True)
        before=build(p)
        cutoff=pd.Timestamp("2025-11-03")
        p.loc[p.index>cutoff,"MARUTI"]*=1.2
        after=build(p)
        cols=sorted(set(sum(SETS.values(),[])))
        pd.testing.assert_frame_equal(before.loc[:cutoff,cols],after.loc[:cutoff,cols])
