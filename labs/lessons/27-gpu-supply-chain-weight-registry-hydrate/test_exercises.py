import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_direct_scales_with_nodes(self):
        one = impl.hydrate_time(1, 50, 10, 10, "direct")
        many = impl.hydrate_time(100, 50, 10, 10, "direct")
        self.assertAlmostEqual(one, 40)
        self.assertAlmostEqual(many, 4000)

    def test_p2p_grows_slowly(self):
        a = impl.hydrate_time(10, 50, 10, 10, "p2p")
        b = impl.hydrate_time(1000, 50, 10, 10, "p2p")
        self.assertLess(b, impl.hydrate_time(1000, 50, 10, 10, "direct") / 10)
        self.assertGreaterEqual(b, a)


class Todo2(unittest.TestCase):
    def test_pressure(self):
        arts = [{"name": "v1", "compressed_gb": 40, "unpacked_gb": 45}, {"name": "v2", "compressed_gb": 40, "unpacked_gb": 45},
                {"name": "v3", "compressed_gb": 40, "unpacked_gb": 45}]
        p = impl.disk_plan(200, arts, keep_old=2)
        self.assertTrue(p["evict"])
        self.assertNotIn("v3", p["evict"])
        self.assertEqual(p["evict"][0], "v1")

    def test_ok(self):
        p = impl.disk_plan(1000, [{"name": "v1", "compressed_gb": 40, "unpacked_gb": 45}])
        self.assertFalse(p["disk_pressure"])
        self.assertEqual(p["evict"], [])


class Todo3(unittest.TestCase):
    def test_latest_committed(self):
        c = [{"step": 100, "shards_expected": 8, "shards_written": 8, "committed": True},
             {"step": 200, "shards_expected": 8, "shards_written": 8, "committed": True},
             {"step": 300, "shards_expected": 8, "shards_written": 5, "committed": False}]
        self.assertEqual(impl.restorable(c), 200)
        self.assertIsNone(impl.restorable(c[2:]))


if __name__ == "__main__":
    unittest.main()
