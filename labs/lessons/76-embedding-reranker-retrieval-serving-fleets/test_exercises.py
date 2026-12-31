import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_recall(self):
        self.assertAlmostEqual(impl.recall_at_k([[1, 2, 3]], [[1, 2, 4]], 3), 2 / 3)
        self.assertAlmostEqual(impl.recall_at_k([[1, 2], [5, 6]], [[1, 2], [7, 8]], 2), 0.5)
        self.assertAlmostEqual(impl.recall_at_k([], [], 10), 0.0)


class Todo2(unittest.TestCase):
    def test_freshness(self):
        r = impl.freshness_lag({"a": 0, "b": 10, "c": 20}, {"a": 2, "b": 16, "c": None})
        self.assertEqual(r["lags"], {"a": 2, "b": 6})
        self.assertEqual(r["max_lag"], 6)
        self.assertAlmostEqual(r["mean_lag"], 4.0)
        self.assertEqual(r["missing"], ["c"])


class Todo3(unittest.TestCase):
    def test_migration(self):
        r = impl.migration_plan(1000, 10, 400)
        self.assertEqual(r["remaining_docs"], 600)
        self.assertAlmostEqual(r["eta_seconds"], 60.0)
        self.assertFalse(r["can_switch"])
        self.assertTrue(impl.migration_plan(1000, 10, 1000)["can_switch"])
        self.assertFalse(impl.migration_plan(1000, 10, 1000, new_index_complete=False)["can_switch"])


if __name__ == "__main__":
    unittest.main()
