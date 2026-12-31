import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_size(self):
        r = impl.size_pools(20, 4000, 500, 40000, 3000)
        self.assertEqual(r["prefill_workers"], 2)
        self.assertEqual(r["decode_workers"], 4)
        self.assertEqual(r["total_gpus"], 24)


class Todo2(unittest.TestCase):
    def test_transfer(self):
        n = impl.kv_transfer_ms(4000, 327680, "nvlink")
        r = impl.kv_transfer_ms(4000, 327680, "rdma")
        self.assertAlmostEqual(n["kv_mb"], 1310.72)
        self.assertLess(n["transfer_ms"], r["transfer_ms"])
        self.assertAlmostEqual(r["transfer_ms"], 0.5 + 1310.72e6 / 50e9 * 1000)


class Todo3(unittest.TestCase):
    def test_replace(self):
        r = impl.replace_replicas(8, 2, 1, 7)
        self.assertEqual(r["replaced"], 1)
        self.assertEqual(r["serving_after"], 7)
        self.assertTrue(r["meets_slo_capacity"])
        r = impl.replace_replicas(8, 3, 1, 7)
        self.assertFalse(r["meets_slo_capacity"])


if __name__ == "__main__":
    unittest.main()
