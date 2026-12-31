import math
import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_gpus(self):
        self.assertEqual(impl.gpus_needed(100000, 1500, 0.2), math.ceil(120000 / 1500))
        self.assertEqual(impl.gpus_needed(100000, 1500, 0.0), math.ceil(100000 / 1500))


F = {"p50": 80000, "p90": 110000, "p99": 150000, "tokens_per_s_per_gpu_at_slo": 1500}


class Todo2(unittest.TestCase):
    def test_plan(self):
        p = impl.forecast_plan(F)
        self.assertEqual(p["reserved"], math.ceil(80000 / 1500))
        self.assertEqual(p["planned"], math.ceil(110000 * 1.2 / 1500))
        self.assertEqual(p["burst"], math.ceil(150000 * 1.2 / 1500))
        q = impl.forecast_plan(F, 0.5)
        self.assertEqual(q["planned"], math.ceil(p["planned"] * 1.5))


class Todo3(unittest.TestCase):
    def test_cost(self):
        plan = {"reserved": 50, "planned": 90, "burst": 120}
        prices = {"reserved": 2.0, "on_demand": 3.0, "spot": 1.0}
        c = impl.mix_cost(plan, prices, 100)
        self.assertAlmostEqual(c["all_reserved"], 90 * 2.0 * 100)
        self.assertAlmostEqual(c["reserved_plus_burst"], (50 * 2.0 + 40 * 3.0) * 100)
        self.assertAlmostEqual(c["spot_heavy"], (50 * 2.0 + 20 * 1.0 + 20 * 3.0) * 100)


if __name__ == "__main__":
    unittest.main()
