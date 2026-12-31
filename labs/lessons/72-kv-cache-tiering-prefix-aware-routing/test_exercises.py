import unittest

import labkit

impl = labkit.load_impl()

LAT = {"gpu": 0, "host": 8, "nvme": 40, "object": 150}


class Todo1(unittest.TestCase):
    def test_lookup(self):
        tiers = {"gpu": {"a"}, "host": {"b"}, "nvme": {"c"}, "object": {"d"}}
        self.assertEqual(impl.tier_lookup("a", tiers, LAT, 300)["tier"], "gpu")
        self.assertEqual(impl.tier_lookup("c", tiers, LAT, 300)["load_ms"], 40)
        r = impl.tier_lookup("z", tiers, LAT, 300)
        self.assertEqual(r["tier"], "recompute")
        self.assertFalse(r["hit"])


class Todo2(unittest.TestCase):
    def test_route(self):
        reqs = ["p%d" % (i % 6) for i in range(60)]
        rr = impl.route_prefix(reqs, 3, "round_robin", cache_slots=1)
        pa = impl.route_prefix(reqs, 3, "prefix", cache_slots=1)
        self.assertGreater(pa["hit_rate"], rr["hit_rate"])
        self.assertEqual(len(pa["assignment"]), 60)


class Todo3(unittest.TestCase):
    def test_tiers(self):
        sizes = {"gpu": 2, "host": 2, "nvme": 2, "object": 2}
        r = impl.simulate_tiers(["a", "b", "a"], sizes, LAT, 300)
        self.assertEqual(r["hits"]["gpu"], 1)
        r = impl.simulate_tiers(["a", "b", "c", "a"], sizes, LAT, 300)
        self.assertEqual(r["hits"]["host"], 1)
        r = impl.simulate_tiers(["a", "b", "c", "d", "e", "a"], sizes, LAT, 300)
        self.assertEqual(r["hits"]["nvme"], 1)
        r = impl.simulate_tiers(list("abcdefgha"), sizes, LAT, 300)
        self.assertEqual(r["recomputes"], 8)
        self.assertEqual(r["hits"]["object"], 1)
        self.assertEqual(r["dropped"], 0)
        r = impl.simulate_tiers(list("abcdefghi") + ["a"], sizes, LAT, 300)
        self.assertEqual(r["recomputes"], 10)
        self.assertGreater(r["dropped"], 0)


if __name__ == "__main__":
    unittest.main()
