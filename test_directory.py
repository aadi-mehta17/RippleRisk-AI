import unittest
import pandas as pd
import numpy as np
from src.data_collection import ROOT, SYMBOLS


class DirectoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = ROOT/"data"
        cls.d = pd.read_csv(data/"directory.csv",keep_default_na=False)
        cls.frames = [pd.read_csv(data/name,index_col=0) for name in
                      ("study_prices.csv","extended_prices.csv","expanded.csv","largecaps.csv")]
        cls.stocks = SYMBOLS + [c for frame in cls.frames[1:] for c in frame]

    def test_matching(self):
        valid = self.d.ISIN.str.fullmatch(r"IN[A-Z0-9]{9}[0-9]")
        self.assertTrue(self.d.loc[valid,"ISIN"].is_unique)
        self.assertTrue((self.d.loc[~valid,"Records"]==1).all())
        self.assertGreater(self.d.Records.sum(),len(self.d))

    def test_listing_types(self):
        d=self.d
        self.assertTrue((d.Board=="SME").any())
        self.assertTrue(((d.BSE!="")&(d.NSE=="")).any())
        self.assertTrue(((d.BSE=="")&(d.NSE!="")).any())
        self.assertTrue((d.BSE_status=="Suspended").any())

    def test_history(self):
        self.assertGreaterEqual(len(self.stocks),100)
        self.assertEqual(len(self.stocks),len(set(self.stocks)))
        for frame in self.frames[1:]:
            self.assertTrue(frame.index.equals(self.frames[0].index))
            self.assertTrue(np.isfinite(frame).all().all() and (frame>0).all().all())

    def test_industries(self):
        d=self.d
        matched=d[d.NSE.isin(self.stocks)&d.NSE_status.str.contains("Trading list")]
        self.assertEqual(set(self.stocks),set(matched.NSE))
        self.assertTrue((set(d.IndexSector)-{""})<=set(matched.IndexSector))
