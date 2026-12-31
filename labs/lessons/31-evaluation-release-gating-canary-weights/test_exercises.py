import math
import statistics
import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_paired(self):
        b = [0.8, 0.6, 0.9, 0.7, 0.5]
        c = [0.8, 0.5, 0.9, 0.7, 0.6]
        r = impl.paired_diff(b, c)
        d = [x - y for x, y in zip(c, b)]
        self.assertAlmostEqual(r["mean"], sum(d) / 5)
        self.assertAlmostEqual(r["se"], statistics.stdev(d) / math.sqrt(5))
        self.assertAlmostEqual(r["high"] - r["mean"], 1.96 * r["se"])
        self.assertEqual(r["n"], 5)


class Todo2(unittest.TestCase):
    def test_decisions(self):
        self.assertEqual(impl.gate({"low": -0.01, "high": 0.01}), "pass")
        self.assertEqual(impl.gate({"low": -0.08, "high": -0.04}), "fail")
        self.assertEqual(impl.gate({"low": -0.05, "high": 0.01}), "inconclusive")


class Todo3(unittest.TestCase):
    def test_canary(self):
        s = {"ttft_p99_ms": 400, "itl_p99_ms": 30, "error_rate": 0.002}
        self.assertTrue(impl.canary_check(s, {"ttft_p99_ms": 420, "itl_p99_ms": 31, "error_rate": 0.003})["ok"])
        r = impl.canary_check(s, {"ttft_p99_ms": 600, "itl_p99_ms": 31, "error_rate": 0.02})
        self.assertFalse(r["ok"])
        self.assertEqual(r["reasons"], ["errors", "ttft"])


if __name__ == "__main__":
    unittest.main()
