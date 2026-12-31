import math
import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_cardinality(self):
        self.assertEqual(impl.cardinality({"label_values": {"gpu": 8, "node": 100}, "type": "gauge"}), 800)
        self.assertEqual(impl.cardinality({"label_values": {"pod": 1000}, "type": "histogram", "buckets": 12}), 15000)


class Todo2(unittest.TestCase):
    def test_impact(self):
        m = {"label_values": {"pod": 5000, "model": 10, "cell": 4}, "type": "histogram", "buckets": 12}
        r = impl.label_impact(m, 1000000)
        self.assertEqual(r["series"], 5000 * 10 * 4 * 15)
        self.assertTrue(r["over_budget"])
        self.assertEqual(r["impact"][0][0], "pod")


class Todo3(unittest.TestCase):
    def test_pipeline(self):
        r = impl.pipeline_health(5000000, 2000000, {"lag_s": 120, "failed_samples": 100, "sent_samples": 10000, "ha_replicas_deduplicated": False})
        self.assertEqual(r["shards"], math.ceil(5000000 / 2000000))
        self.assertFalse(r["lag_ok"])
        self.assertAlmostEqual(r["failure_ratio"], 0.01)
        self.assertTrue(r["double_counting"])


if __name__ == "__main__":
    unittest.main()
