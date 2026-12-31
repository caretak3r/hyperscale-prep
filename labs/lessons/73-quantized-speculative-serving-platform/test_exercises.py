import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_gate(self):
        self.assertTrue(impl.accuracy_gate(0.80, 0.795)["passed"])
        r = impl.accuracy_gate(0.80, 0.77)
        self.assertFalse(r["passed"])
        self.assertEqual(r["reasons"], ["accuracy drop"])
        self.assertEqual(impl.accuracy_gate(0.80, 0.80, signed=False)["reasons"], ["unsigned artifact"])


class Todo2(unittest.TestCase):
    def test_spec(self):
        hi = impl.spec_decode(4, 0.9)
        lo = impl.spec_decode(4, 0.3)
        self.assertGreater(hi["speedup"], 1.0)
        self.assertLess(lo["speedup"], hi["speedup"])
        self.assertAlmostEqual(impl.spec_decode(3, 1.0)["mean_accept_length"], 4.0)
        self.assertAlmostEqual(impl.spec_decode(3, 0.0)["mean_accept_length"], 1.0)


class Todo3(unittest.TestCase):
    def test_choose(self):
        hi = impl.choose_draft_len(0.9)
        lo = impl.choose_draft_len(0.4)
        self.assertGreaterEqual(hi["best_len"], lo["best_len"])
        self.assertEqual(len(hi["results"]), 6)


if __name__ == "__main__":
    unittest.main()
