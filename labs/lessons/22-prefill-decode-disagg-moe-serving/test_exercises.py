import math
import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_sizes(self):
        r = impl.size_pools(10, 1000, 200, 20000, 3000, 0.3)
        self.assertEqual(r["prefill_gpus"], math.ceil(10 * 1000 * 1.3 / 20000))
        self.assertEqual(r["decode_gpus"], math.ceil(10 * 200 * 1.3 / 3000))

    def test_minimum_one(self):
        r = impl.size_pools(0.001, 10, 10, 20000, 3000)
        self.assertEqual(r["prefill_gpus"], 1)
        self.assertEqual(r["decode_gpus"], 1)


class Todo2(unittest.TestCase):
    def test_transfer(self):
        ms = impl.kv_transfer_ms(1000, 131072, 400, 2.0)
        self.assertAlmostEqual(ms, 2.0 + 1000 * 131072 * 8 / 400e9 * 1000)

    def test_slower_link(self):
        fast = impl.kv_transfer_ms(4000, 131072, 400)
        slow = impl.kv_transfer_ms(4000, 131072, 25)
        self.assertGreater(slow, fast * 5)


class Todo3(unittest.TestCase):
    def test_balanced(self):
        r = impl.expert_balance([100, 100, 100, 100])
        self.assertAlmostEqual(r["imbalance"], 1.0)
        self.assertEqual(r["hot_experts"], [])

    def test_hot(self):
        r = impl.expert_balance([400, 50, 50, 100, 100, 100, 100, 100])
        self.assertEqual(r["hot_experts"], [0])
        self.assertGreater(r["imbalance"], 3)

    def test_zero(self):
        self.assertEqual(impl.expert_balance([0, 0])["imbalance"], 0.0)


if __name__ == "__main__":
    unittest.main()
