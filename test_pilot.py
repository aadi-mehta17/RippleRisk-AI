import unittest
import pandas as pd
from src.preprocessing import features, FEATURES
from src.data_collection import PRICES
from src.knowledge_graph import build_graph


class PilotTests(unittest.TestCase):
    def test_future_prices_only_change_labels(self):
        prices = pd.read_csv(PRICES, index_col="Date", parse_dates=True)
        before = features(prices)
        date = before.dropna().index[100]
        prices.loc[prices.index > date, "MARUTI"] *= 2
        after = features(prices)
        pd.testing.assert_frame_equal(before.loc[:date, FEATURES], after.loc[:date, FEATURES])
        self.assertFalse(before.loc[date, "excess"].equals(after.loc[date, "excess"]))

    def test_scenario(self):
        graph = build_graph()
        self.assertEqual(len(graph), 10)
        self.assertTrue(graph.has_edge("MARUTI", "MOTHERSON"))
        self.assertTrue(all(d["status"] == "hypothetical" for _, _, d in graph.edges(data=True)))
