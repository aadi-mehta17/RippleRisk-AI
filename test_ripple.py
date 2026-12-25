import unittest
from ripple import NETWORK, exposure


class ExposureTests(unittest.TestCase):
    def test_strongest_route(self):
        result = exposure(NETWORK, "Auto", 0.4)
        self.assertEqual(result["Steel"][1], ("Auto", "Components", "Steel"))
        self.assertAlmostEqual(result["Mining"][0], 0.048)
        self.assertNotIn("Retail", result)

    def test_cycle(self):
        self.assertEqual(len(exposure({"A": {"B": 1}, "B": {"A": 1}}, "A", 1)), 2)

    def test_zero(self):
        self.assertEqual(exposure(NETWORK, "Auto", 0), {})

    def test_invalid(self):
        with self.assertRaises(ValueError):
            exposure(NETWORK, "Auto", 1.1)
