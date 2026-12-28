import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("torch"), "Optional PyTorch graph dependency is unavailable")
class GraphLearningTests(unittest.TestCase):
    def test_two_hop_direction_and_training(self):
        import torch
        from src.graph_learning import DirectedRiskGNN, fit_graphs
        torch.manual_seed(7)
        x = torch.zeros(4, 4)
        x[0, 0] = 1
        a = torch.zeros(4, 4)
        a[1, 0], a[2, 1] = 1, 1
        model = DirectedRiskGNN()
        with torch.no_grad():
            actual = model(x, a)
            no_edges = model(x, torch.zeros_like(a))
        self.assertNotEqual(actual[2].item(), no_edges[2].item())
        self.assertEqual(actual[3].item(), no_edges[3].item())
        fitted = fit_graphs([(x, a, torch.tensor([1., 1., 0.]))], epochs=5)
        self.assertTrue(torch.isfinite(fitted(x, a)).all())
        with self.assertRaises(ValueError):
            model(x, -torch.ones_like(a))
