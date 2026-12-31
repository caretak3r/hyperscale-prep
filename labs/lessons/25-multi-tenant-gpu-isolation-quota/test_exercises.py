import unittest

import labkit

impl = labkit.load_impl()

TENANTS = [
    {"name": "a", "guaranteed": 4, "demand": 4},
    {"name": "b", "guaranteed": 4, "demand": 2},
    {"name": "c", "guaranteed": 4, "demand": 10},
]


class Todo1(unittest.TestCase):
    def test_fair_share(self):
        a = impl.allocate_fair(12, TENANTS)
        self.assertEqual(a["a"], 4)
        self.assertEqual(a["b"], 2)
        self.assertEqual(a["c"], 6)
        self.assertEqual(sum(a.values()), 12)

    def test_never_exceeds_demand(self):
        a = impl.allocate_fair(100, TENANTS)
        for t in TENANTS:
            self.assertLessEqual(a[t["name"]], t["demand"])


class Todo2(unittest.TestCase):
    def test_detect(self):
        s = [
            {"tenant": "a", "usage": 4, "baseline_usage": 4, "latency_p99": 200, "baseline_latency_p99": 100},
            {"tenant": "b", "usage": 2, "baseline_usage": 2, "latency_p99": 100, "baseline_latency_p99": 100},
            {"tenant": "c", "usage": 9, "baseline_usage": 4, "latency_p99": 110, "baseline_latency_p99": 100},
        ]
        self.assertEqual(impl.noisy_neighbors(s), ["c"])

    def test_spike_without_impact(self):
        s = [
            {"tenant": "a", "usage": 4, "baseline_usage": 4, "latency_p99": 100, "baseline_latency_p99": 100},
            {"tenant": "c", "usage": 9, "baseline_usage": 4, "latency_p99": 100, "baseline_latency_p99": 100},
        ]
        self.assertEqual(impl.noisy_neighbors(s), [])


class Todo3(unittest.TestCase):
    def test_reclaim(self):
        alloc = {"a": 4, "b": 2, "c": 6}
        r = impl.borrow_reclaim(alloc, TENANTS, {"name": "b", "guaranteed": 4, "demand": 4})
        self.assertEqual(r["allocations"]["b"], 4)
        self.assertEqual(r["reclaimed"], {"c": 2})
        self.assertEqual(r["allocations"]["c"], 4)


if __name__ == "__main__":
    unittest.main()
