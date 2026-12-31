import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_memory(self):
        self.assertAlmostEqual(impl.adapter_memory_mb(896, 24, 8), 24 * 2 * 2 * 896 * 8 * 2 / 1e6)
        self.assertAlmostEqual(impl.adapter_memory_mb(4096, 32, 16, targets=4), 32 * 4 * 2 * 4096 * 16 * 2 / 1e6)


class Todo2(unittest.TestCase):
    def test_residency(self):
        r = impl.simulate_residency(["a", "b", "a", "b"], 2)
        self.assertEqual(r["hits"], 2)
        self.assertEqual(r["loads"], 2)
        self.assertEqual(r["evictions"], 0)
        r = impl.simulate_residency(["a", "b", "c", "a"], 2)
        self.assertEqual(r["loads"], 4)
        self.assertEqual(r["evictions"], 2)
        self.assertAlmostEqual(r["added_latency_ms"], 200)


class Todo3(unittest.TestCase):
    def test_route(self):
        import random
        rng = random.Random(7)
        reqs = ["a%d" % rng.randrange(12) for _ in range(600)]
        rr = impl.route_adapters(reqs, 3, 4, "round_robin")
        af = impl.route_adapters(reqs, 3, 4, "affinity")
        self.assertLess(af["loads"], rr["loads"])
        self.assertEqual(af["loads"] + af["hits"], 600)


if __name__ == "__main__":
    unittest.main()
