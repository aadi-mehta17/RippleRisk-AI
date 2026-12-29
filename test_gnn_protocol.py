import unittest
from pathlib import Path
import pandas as pd
import numpy as np


class GNNProtocolTests(unittest.TestCase):
    def test_saved_guard_uses_only_prior_events(self):
        data = pd.read_csv(Path(__file__).parent / 'documentation/directed-gnn-predictions.csv')
        dated = data.inner_validation_date.notna()
        self.assertTrue((data.loc[dated, 'inner_validation_date'] < data.loc[dated, 'date']).all())
        self.assertTrue(data.graph_weight.isin([0, .25, .5, 1]).all())
        np.testing.assert_allclose(data.guarded_graph,
            (1-data.graph_weight)*data.no_edges + data.graph_weight*data.directed_gnn)
        self.assertTrue(data[['no_edges', 'directed_gnn', 'guarded_graph', 'historical_rate']].ge(0).all().all())
        self.assertTrue(data[['no_edges', 'directed_gnn', 'guarded_graph', 'historical_rate']].le(1).all().all())
