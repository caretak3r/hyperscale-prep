import unittest

import labkit

impl = labkit.load_impl()

SEARCH = ["ns.svc.cluster.local", "svc.cluster.local", "cluster.local"]


class Todo1(unittest.TestCase):
    def test_queries(self):
        self.assertEqual(impl.dns_queries("api.example.com", 5, SEARCH), 4)
        self.assertEqual(impl.dns_queries("api.example.com.", 5, SEARCH), 1)
        self.assertEqual(impl.dns_queries("a.b.c.d.e.example.com", 5, SEARCH), 1)
        self.assertEqual(impl.dns_queries("api.example.com", 2, SEARCH), 1)


class Todo2(unittest.TestCase):
    def test_cache(self):
        q = [{"t": 0, "name": "a"}, {"t": 1, "name": "a"}, {"t": 40, "name": "a"}, {"t": 41, "name": "b"}]
        r = impl.cache_sim(q, 30)
        self.assertEqual(r["hits"], 1)
        self.assertEqual(r["misses"], 3)
        self.assertAlmostEqual(r["hit_rate"], 0.25)


class Todo3(unittest.TestCase):
    def test_fanout(self):
        r = impl.endpoint_fanout(10000, 60, 4)
        self.assertEqual(r["updates_per_min"], 600000)
        f = impl.endpoint_fanout(10000, 60, 4, filtered=True, interested_fraction=0.01)
        self.assertAlmostEqual(f["updates_per_min"], 6000)


if __name__ == "__main__":
    unittest.main()
