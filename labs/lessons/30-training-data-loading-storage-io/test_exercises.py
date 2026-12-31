import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(impl.loader_throughput(1.0, 4, 0.5, 10), 1.0)
        self.assertEqual(impl.loader_throughput(10, 2, 0.5, 10), 1.0)
        self.assertEqual(impl.loader_throughput(10, 64, 0.5, 3), 3)


class Todo2(unittest.TestCase):
    def test_stall(self):
        r = impl.stall_fraction(2.0, 1.0, 1.0)
        self.assertAlmostEqual(r["wait_seconds"], 1.0)
        self.assertAlmostEqual(r["stall_fraction"], 0.5)
        r = impl.stall_fraction(0.5, 1.0, 1.0)
        self.assertEqual(r["wait_seconds"], 0)
        self.assertEqual(r["gpu_utilization"], 1.0)


class Todo3(unittest.TestCase):
    def test_hits(self):
        trace = [1, 2, 3, 1, 2, 3]
        self.assertAlmostEqual(impl.cache_hit_rate(trace, 3), 0.5)
        self.assertAlmostEqual(impl.cache_hit_rate(trace, 2), 0.0)
        self.assertEqual(impl.cache_hit_rate([], 2), 0.0)


if __name__ == "__main__":
    unittest.main()
