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

    def test_independent_model_requires_twenty_complete_sessions(self):
        from checks.frozen_review import evaluate_frozen
        dates=pd.bdate_range("2026-01-02",periods=21).strftime("%Y-%m-%d").tolist()
        adjusted=pd.DataFrame({"A":np.linspace(100,90,21),"B":np.linspace(100,110,21)},index=dates)
        scores={"A":.7,"B":.2}
        with self.assertRaises(ValueError):
            evaluate_frozen(scores,dates[0],adjusted,dates[1:20])
        with self.assertRaises(ValueError):
            evaluate_frozen(scores,dates[0],adjusted.drop(dates[10]),dates[1:])
        result=evaluate_frozen(scores,dates[0],adjusted,dates[1:])
        self.assertEqual(result["outcome_date"],dates[-1])
        self.assertEqual(result["positive_events"],1)
        self.assertAlmostEqual(result["brier"],.065)

    def test_weekly_backup_roundtrip(self):
        import sqlite3
        from datetime import date, timedelta
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from contextlib import closing
        from src.backup import weekly_backup
        with TemporaryDirectory() as folder:
            source=Path(folder)/"source.sqlite3"
            target=Path(folder)/"backups"
            with closing(sqlite3.connect(source)) as db,db:
                db.execute("CREATE TABLE accounts (name TEXT)")
                db.execute("INSERT INTO accounts VALUES ('example')")
            first=weekly_backup(source,target,date.today())
            self.assertEqual(weekly_backup(source,target,date.today()),first)
            second=weekly_backup(source,target,date.today()+timedelta(days=7))
            self.assertNotEqual(first,second)
            for copy in (first,second):
                with closing(sqlite3.connect(copy)) as db:
                    self.assertEqual(db.execute("SELECT name FROM accounts").fetchone(),("example",))
