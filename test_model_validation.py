import unittest
import pandas as pd
from src.model_validation import check_temporal_split, event_comparison


class ModelValidationTests(unittest.TestCase):
    def test_temporal_cutoff_excludes_unfinished_labels(self):
        train=pd.DataFrame({'end':['2020-03-20','2020-03-23'],'outcome':[0,1]})
        test=pd.DataFrame({'date':['2020-03-23']})
        with self.assertRaises(ValueError):check_temporal_split(train,test)
        test.date='2020-03-24'
        check_temporal_split(train,test)

    def test_events_receive_equal_weight_even_when_row_counts_differ(self):
        rows=pd.DataFrame({'date':['2020-01-01','2020-02-01','2020-02-01'],
            'event':['one','two','two'],'kind':['recall','production','production'],
            'symbol':['A','A','B'],'outcome':[0,1,1],
            'historical_rate':[.5,.5,.5],'candidate':[1,1,1]})
        result=event_comparison(rows,['historical_rate','candidate'])
        self.assertAlmostEqual(result['event_weighted_brier']['candidate'],.5)
        self.assertAlmostEqual(result['paired_comparisons']['candidate']['brier_minus_baseline'],.25)
        # Four equally weighted cluster draws have deltas -.25, .25, .25, .75;
        # the reported percentiles use NumPy's linear interpolation.
        interval=result['paired_comparisons']['candidate']['event_resampling_95']
        self.assertAlmostEqual(interval[0],-.2125)
        self.assertAlmostEqual(interval[1],.7125)
        rows.loc[0,'candidate']=float('nan')
        with self.assertRaises(ValueError):event_comparison(rows,['historical_rate','candidate'])
