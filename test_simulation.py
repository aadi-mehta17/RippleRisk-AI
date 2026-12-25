import unittest
import numpy as np
import pandas as pd
from src.simulation import simulate, scenario
from src.knowledge_graph import build_graph


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.p = pd.DataFrame({"A": range(10,40), "B": range(20,80,2)})
        self.h = pd.Series({"A": 100., "B": 200.})
        self.zero = self.h * 0

    def test_no_shock(self):
        a,b = simulate(self.p,self.h,self.zero,paths=20)
        np.testing.assert_allclose(a,b)

    def test_full_shock_and_reproducibility(self):
        a,b = simulate(self.p,self.h,self.zero+1,days=7,paths=30)
        np.testing.assert_allclose(b,0)
        np.testing.assert_array_equal(a,simulate(self.p,self.h,self.zero,7,30)[0])

    def test_joint_sampling(self):
        a,b = simulate(self.p,self.h,pd.Series({"A":1,"B":0}),paths=50)
        np.testing.assert_allclose(b,a*2/3)

    def test_flat_market(self):
        a,b = simulate(self.p*0+1,self.h,self.zero+.2,paths=10)
        np.testing.assert_allclose(a,300)
        np.testing.assert_allclose(b,240)

    def test_example(self):
        frame = scenario(build_graph(),"MARUTI",.4,.25)
        self.assertAlmostEqual(frame.Haircut.sum()*100000,14000)
        self.assertEqual(frame.loc["MOTHERSON","Exposure"],.1)

    def test_invalid(self):
        for amounts in [self.zero, -self.h, self.h*np.nan]:
            with self.assertRaises(ValueError):
                simulate(self.p,amounts,self.zero)
