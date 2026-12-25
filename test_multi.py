import unittest
import numpy as np
import pandas as pd
import json
from src.multi_sector import design,peers,FIELDS,OUT
from src.announcements import classify,parse_feed
from src.analytics import analyze
from src.extension import original
from src.screener import screen,DATA


class MultiTests(unittest.TestCase):
    def test_peers(self):
        r=pd.DataFrame({"one":[.1],"two":[.2],"three":[.4]})
        self.assertAlmostEqual(peers(r).one.iloc[0],.3)
        r["one"]=.9
        self.assertAlmostEqual(peers(r).one.iloc[0],.3)

    def test_future_change(self):
        p=original().iloc[:200,:6]
        a=design(p)
        p.iloc[141:,0]*=1.5
        b=design(p)
        pd.testing.assert_frame_equal(a.loc[:p.index[140],FIELDS],b.loc[:p.index[140],FIELDS])

    def test_challenger_features_and_explanations(self):
        from src.model_challenger import feature_panel, FEATURES
        prices=original().iloc[:200,:6].copy()
        before=feature_panel(prices)
        prices.iloc[141:,0]*=1.5
        after=feature_panel(prices)
        columns=list(dict.fromkeys(field for names in FEATURES.values() for field in names))
        pd.testing.assert_frame_equal(before.loc[:prices.index[140],columns],after.loc[:prices.index[140],columns])
        report=json.loads((OUT/"challenger.json").read_text())
        explanations=json.loads((OUT/"challenger_explanations.json").read_text())
        self.assertEqual(report["selected"],min(FEATURES,key=report["validation"].get))
        self.assertEqual(len(explanations),report["symbols"])
        for row in explanations.values():
            logit=row["base_log_odds"]+sum(row["contributions"].values())
            self.assertAlmostEqual(1/(1+np.exp(-logit)),row["score"])

    def test_logit_reconstruction(self):
        scores=json.loads((OUT/"explanations.json").read_text())
        self.assertEqual(len(scores),218)
        for row in scores.values():
            logit=row["base_log_odds"]+sum(row["contributions"].values())
            self.assertAlmostEqual(1/(1+np.exp(-logit)),row["score"])

    def test_study_results(self):
        df=pd.read_csv(OUT/"multi_predictions.csv")
        report=json.loads((OUT/"multi_sector.json").read_text())
        self.assertFalse(df.duplicated(["date","symbol"]).any())
        self.assertTrue(df.date.str.startswith("2026-").all())
        for model,metrics in report["test"].items():
            self.assertAlmostEqual(((df.actual-df[model])**2).mean(),metrics["brier"])

    def test_allocation(self):
        p=original()
        for n in [2,5,20]:
            holdings=dict.fromkeys(p.columns[:n],500)
            r=analyze(p,holdings,1/n)
            np.testing.assert_allclose(list(r["comparison"]["min_variance"]["weights"].values()),1/n,atol=1e-6)
        with self.assertRaises(ValueError):
            analyze(p,{"ITC":1,"TCS":1},.4)

    def test_portfolio_no_lookahead(self):
        p=original()
        h={"TCS":1,"RELIANCE":1,"ITC":1}
        def weights():
            return analyze(p,h,.65)["comparison"]["min_variance"]["weights"]
        old=weights()
        p.loc["2025","ITC"]*=2
        self.assertEqual(old,weights())

    def test_classifier(self):
        self.assertEqual(classify("temporary shutdown")[1],"Adverse")
        self.assertEqual(classify("no temporary shutdown")[1],"Unclear")
        self.assertEqual(classify("receipt of purchase order")[1],"Favourable")

    def test_feed_link_guard(self):
        d=pd.read_csv(DATA/"directory.csv",dtype=str,keep_default_na=False)
        item=b"<rss><channel><item><title>A</title><link>https://example.org/test</link><pubDate>23-Dec-2026 10:10:00</pubDate></item></channel></rss>"
        with self.assertRaises(ValueError):
            parse_feed(item,"NSE",d)

    def test_dates(self):
        d=pd.read_csv(DATA/"directory.csv",dtype=str,keep_default_na=False)
        for v in ["NSE","BSE"]:
            view=screen(d,v)
            self.assertFalse(view.ISIN.duplicated().any())
            self.assertTrue(view.date.nunique()==1)

    def test_held_out_uncertainty(self):
        from src.multi_sector import uncertainty
        df=pd.read_csv(OUT/"multi_predictions.csv",index_col=[0,1])
        report=json.loads((OUT/"multi_sector.json").read_text())
        for record in report["brier_gain"]:
            result=uncertainty(df,report["selected"],record["block_dates"])
            np.testing.assert_allclose(result["percentile_95"],record["percentile_95"])
            self.assertAlmostEqual(result["mean_gain"],report["test"]["constant"]["brier"]-report["test"][report["selected"]]["brier"])

    def test_portable_model(self):
        m=json.loads((OUT/"multi_sector.json").read_text())["parameters"]
        for row in json.loads((OUT/"explanations.json").read_text()).values():
            x=np.array([row["inputs"][k] for k in m["fields"]])
            z=(x-m["mean"])/m["scale"]
            self.assertAlmostEqual(row["score"],1/(1+np.exp(-(z@m["coefficients"]+m["intercept"]))))

    def test_minimum_history_for_screening(self):
        from src.refresh import guard
        with self.assertRaisesRegex(ValueError,"21 sessions"):
            guard(dict(sessions={"NSE":20,"BSE":21},active=5500,classified=5500),None)

    def test_export_preserves_numbers(self):
        from src.workspace import spreadsheet_csv
        data=pd.DataFrame({"company":["  =1+1","A"],"change":[-1.25,2.]})
        csv=spreadsheet_csv(data).decode("utf-8-sig")
        self.assertIn("'  =1+1,-1.25",csv)
        self.assertEqual(data.company.iloc[0],"  =1+1")

    def test_review_budget_splits_ties(self):
        from src.multi_sector import review_budget
        index=pd.MultiIndex.from_product([[pd.Timestamp("2026-04-02")],["A","B","C","D"]])
        data=pd.DataFrame({"actual":[1,0,1,0],"constant":[.3]*4,"model":[.9,.7,.6,.2]},index=index)
        result=review_budget(data,["constant","model"],.25)
        self.assertEqual(result["reviewed"],1)
        self.assertEqual(result["results"]["constant"]["precision"],.5)
        self.assertEqual(result["results"]["model"]["precision"],1)
        self.assertEqual(result["results"]["model"]["event_capture"],.5)
