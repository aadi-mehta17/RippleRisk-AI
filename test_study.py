import unittest
import pandas as pd
from src.backtest import split
from src.preprocessing import features
from src.study_data import STUDY, validate


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prices = pd.read_csv(STUDY, index_col="Date", parse_dates=True)
        cls.data = features(cls.prices).dropna()

    def test_year_boundaries(self):
        for year in range(2021, 2026):
            train, test = split(self.data, year)
            self.assertLess(train.end.max(), pd.Timestamp(year, 1, 1))
            self.assertEqual(set(test.index.year), {year})
            self.assertEqual(set(test.end.dt.year), {year})

    def test_return_label(self):
        row = self.data.iloc[0]
        i = self.prices.index.get_loc(row.name)
        change = self.prices.iloc[i+20] / self.prices.iloc[i] - 1
        self.assertEqual(row.end, self.prices.index[i+20])
        self.assertAlmostEqual(row.excess, change[row.company]-change.NIFTY_AUTO)

    def test_benchmark_gaps(self):
        gaps = self.prices.index[self.prices.NIFTY_AUTO.isna()]
        self.assertFalse(self.data.index.isin(gaps).any())
        self.assertFalse(self.data.end.isin(gaps).any())

    def test_corrupt_prices(self):
        validate(self.prices)
        for value in (0, -1, float("inf"), float("nan")):
            bad = self.prices.copy()
            bad.iloc[0, 0] = value
            with self.assertRaises(ValueError):
                validate(bad)

    def test_duplicate_date(self):
        with self.assertRaises(ValueError):
            validate(pd.concat([self.prices, self.prices.tail(1)]))
