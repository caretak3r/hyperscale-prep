import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_fanout(self):
        r = impl.watch_fanout(10000, 2000, 4, 60)
        self.assertEqual(r["events_per_min"], 600000)
        self.assertAlmostEqual(r["relist_mb"], 10000 * 2000 * 4 / 1024)


LEVELS = {"leader-election": {"share": 0.2, "queue_limit": 10}, "workload": {"share": 0.5, "queue_limit": 20}, "batch": {"share": 0.3, "queue_limit": 5}}


class Todo2(unittest.TestCase):
    def test_isolation(self):
        reqs = [{"level": "batch", "cost": 1} for _ in range(200)]
        reqs += [{"level": "leader-election", "cost": 1} for _ in range(10)]
        s = impl.apf_simulate(reqs, LEVELS, 20)
        self.assertEqual(s["leader-election"]["rejected"], 0)
        self.assertGreater(s["batch"]["rejected"], 0)

    def test_counts(self):
        reqs = [{"level": "workload", "cost": 1} for _ in range(5)]
        s = impl.apf_simulate(reqs, LEVELS, 20)
        self.assertEqual(s["workload"]["executed"] + s["workload"]["queued"] + s["workload"]["rejected"], 5)


class Todo3(unittest.TestCase):
    def test_etcd(self):
        r = impl.etcd_capacity([{"name": "pods", "count": 100000, "avg_kb": 8}, {"name": "events", "count": 500000, "avg_kb": 2}], 1.5)
        self.assertEqual(r["top"], "events")
        self.assertTrue(r["alarm"])
        self.assertFalse(impl.etcd_capacity([{"name": "pods", "count": 1000, "avg_kb": 8}], 8)["alarm"])


if __name__ == "__main__":
    unittest.main()
