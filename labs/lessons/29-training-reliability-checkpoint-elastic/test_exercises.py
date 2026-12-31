import math
import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_interval(self):
        r = impl.optimal_interval(120, 4 * 3600)
        self.assertAlmostEqual(r["young"], math.sqrt(2 * 120 * 14400))
        self.assertAlmostEqual(r["daly"], r["young"] + 120)


class Todo2(unittest.TestCase):
    def test_goodput(self):
        g = impl.training_goodput(86400, 3, 120, 1800, 600)
        overhead = 86400 / 1800 * 120
        self.assertAlmostEqual(g["overhead_seconds"], overhead)
        self.assertAlmostEqual(g["lost_seconds"], 3 * 900)
        self.assertAlmostEqual(g["goodput"], (86400 - overhead - 2700 - 1800) / 86400)

    def test_short_interval_more_overhead(self):
        a = impl.training_goodput(86400, 0, 120, 300, 600)
        b = impl.training_goodput(86400, 0, 120, 3600, 600)
        self.assertLess(a["goodput"], b["goodput"])


class Todo3(unittest.TestCase):
    def test_detect(self):
        st = {0: [1.0, 1.1, 1.0], 1: [1.0, 1.0, 1.05], 2: [2.2, 2.3, 2.2], 3: [], 4: [9, 9, 9]}
        d = impl.detect_stragglers(st)
        self.assertEqual(d[0], "ok")
        self.assertEqual(d[2], "straggler")
        self.assertEqual(d[3], "failed")
        self.assertEqual(d[4], "timeout")


if __name__ == "__main__":
    unittest.main()
