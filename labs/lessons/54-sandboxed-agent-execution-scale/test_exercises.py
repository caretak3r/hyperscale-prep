import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_pool(self):
        claims = [{"id": "c%d" % i, "cold": False} for i in range(10)]
        r = impl.simulate_pool(claims, pool_target=5, refill_per_step=1)
        self.assertEqual(r["warm"], 10)
        self.assertEqual(r["p95_ms"], 200)
        claims = [{"id": "c%d" % i, "cold": True} for i in range(10)]
        r = impl.simulate_pool(claims, pool_target=5)
        self.assertEqual(r["cold"], 10)
        self.assertEqual(r["p95_ms"], 40000)
        burst = [{"id": "b%d" % i, "cold": False} for i in range(8)]
        r = impl.simulate_pool(burst, pool_target=3, refill_per_step=0)
        self.assertEqual(r["warm"], 3)
        self.assertEqual(r["cold"], 5)
        self.assertEqual(r["min_pool"], 0)


class Todo2(unittest.TestCase):
    def test_stale(self):
        m = [{"name": "p1", "template_hash": "old", "claimed": False}, {"name": "p2", "template_hash": "new", "claimed": False},
             {"name": "s1", "template_hash": "old", "claimed": True}]
        r = impl.stale_members(m, "new", "OnReplenish")
        self.assertEqual(r["stale"], ["p1"])
        self.assertEqual(r["served_stale_risk"], ["p1"])
        r = impl.stale_members(m, "new", "Recreate")
        self.assertEqual(r["replaced"], ["p1"])
        self.assertEqual(r["served_stale_risk"], [])
        self.assertTrue(impl.stale_members(m, "new", "Whatever")["unknown_policy"])


class Todo3(unittest.TestCase):
    def test_cost(self):
        self.assertAlmostEqual(impl.pool_cost("warm", 100, 0.05, 0.01, warm_pool_size=20, startup_s=0.2)["cost_per_hour"], 1.0)
        self.assertAlmostEqual(impl.pool_cost("cold", 100, 0.05, 0.01, startup_s=40)["cost_per_hour"], 1.0)
        self.assertAlmostEqual(impl.pool_cost("snapshot", 100, 0.05, 0.01, snapshot_cost=0.002, warm_pool_size=20, startup_s=1.5)["cost_per_hour"], 0.4)
        with self.assertRaises(ValueError):
            impl.pool_cost("magic", 1, 1, 1)


if __name__ == "__main__":
    unittest.main()
