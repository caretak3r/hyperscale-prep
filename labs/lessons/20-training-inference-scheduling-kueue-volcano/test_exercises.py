import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_quota(self):
        q = {"nominal": 8, "used": 4, "borrowing_limit": 4, "borrowed": 0}
        r = impl.admit_quota(q, {"gpus": 4}, 0)
        self.assertTrue(r["admitted"])
        self.assertEqual(r["reason"], "quota")
        self.assertEqual(q["used"], 8)

    def test_borrow(self):
        q = {"nominal": 8, "used": 8, "borrowing_limit": 4, "borrowed": 0}
        r = impl.admit_quota(q, {"gpus": 2}, 10)
        self.assertTrue(r["admitted"])
        self.assertEqual(r["borrowed"], 2)
        self.assertEqual(q["borrowed"], 2)

    def test_borrow_limits(self):
        q = {"nominal": 8, "used": 8, "borrowing_limit": 4, "borrowed": 3}
        self.assertFalse(impl.admit_quota(q, {"gpus": 2}, 10)["admitted"])
        q = {"nominal": 8, "used": 8, "borrowing_limit": 4, "borrowed": 0}
        self.assertFalse(impl.admit_quota(q, {"gpus": 2}, 1)["admitted"])


class Todo2(unittest.TestCase):
    def test_order(self):
        pending = [{"name": "a1", "team": "a", "submitted": 1}, {"name": "b1", "team": "b", "submitted": 2}, {"name": "a2", "team": "a", "submitted": 3}]
        self.assertEqual(impl.fair_share_order(pending, {"a": 8, "b": 2}, {"a": 1, "b": 1}), ["b1", "a1", "a2"])

    def test_weights(self):
        pending = [{"name": "a1", "team": "a", "submitted": 1}, {"name": "b1", "team": "b", "submitted": 2}]
        self.assertEqual(impl.fair_share_order(pending, {"a": 8, "b": 3}, {"a": 4, "b": 1}), ["a1", "b1"])


class Todo3(unittest.TestCase):
    def test_gang(self):
        ws = [{"name": "big", "pods": 8, "gpus_per_pod": 1}, {"name": "small", "pods": 2, "gpus_per_pod": 1}]
        r = impl.gang_admit(ws, 6)
        self.assertEqual(r["admitted"], ["small"])
        self.assertEqual(r["pending"], ["big"])
        self.assertEqual(r["free_gpus"], 4)


if __name__ == "__main__":
    unittest.main()
