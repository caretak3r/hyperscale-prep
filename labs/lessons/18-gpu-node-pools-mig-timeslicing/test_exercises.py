import unittest

import labkit

impl = labkit.load_impl()


def nodes():
    return [
        {"name": "a100-1", "sku": "a100", "gpus": [
            {"id": "g0", "healthy": True, "mig": [{"profile": "1g.6gb", "used": False} for _ in range(7)], "shared_slots": 0, "shared_used": 0},
            {"id": "g1", "healthy": True, "mig": [], "shared_slots": 4, "shared_used": 0}]},
        {"name": "rtx-1", "sku": "rtx3090", "gpus": [
            {"id": "g0", "healthy": True, "mig": [], "shared_slots": 2, "shared_used": 0}]},
    ]


class Todo1(unittest.TestCase):
    def test_whole(self):
        ns = nodes()
        r = impl.allocate_gpu({"mode": "whole", "count": 1, "sku": "rtx3090"}, ns)
        self.assertEqual(r["node"], "rtx-1")
        self.assertEqual(r["devices"], ["g0"])
        r2 = impl.allocate_gpu({"mode": "whole", "count": 1, "sku": "rtx3090"}, ns)
        self.assertIsNone(r2["node"])

    def test_mig(self):
        ns = nodes()
        r = impl.allocate_gpu({"mode": "mig", "count": 3, "profile": "1g.6gb"}, ns)
        self.assertEqual(r["node"], "a100-1")
        self.assertEqual(len(r["devices"]), 3)
        r2 = impl.allocate_gpu({"mode": "whole", "count": 1, "sku": "a100"}, ns)
        self.assertEqual(r2["devices"], ["g1"])

    def test_shared(self):
        ns = nodes()
        r = impl.allocate_gpu({"mode": "shared", "count": 2, "sku": "rtx3090"}, ns)
        self.assertEqual(r["node"], "rtx-1")
        r2 = impl.allocate_gpu({"mode": "shared", "count": 1, "sku": "rtx3090"}, ns)
        self.assertIsNone(r2["node"])

    def test_unhealthy_skipped(self):
        ns = nodes()
        ns[1]["gpus"][0]["healthy"] = False
        self.assertIsNone(impl.allocate_gpu({"mode": "whole", "count": 1, "sku": "rtx3090"}, ns)["node"])


class Todo2(unittest.TestCase):
    def test_sku(self):
        node = {"labels": {"sku": "a100"}, "taints": ["sku=a100:NoSchedule"]}
        self.assertTrue(impl.sku_allowed({"required_sku": "a100", "tolerations": ["sku=a100:NoSchedule"]}, node))
        self.assertFalse(impl.sku_allowed({"required_sku": "rtx3090", "tolerations": ["sku=a100:NoSchedule"]}, node))
        self.assertFalse(impl.sku_allowed({"required_sku": "a100", "tolerations": []}, node))


class Todo3(unittest.TestCase):
    def test_health(self):
        r = impl.gpu_pool_health([{"healthy": True}, {"healthy": False}, {"healthy": True}, {"healthy": True}], [1, 2, 3, 100])
        self.assertAlmostEqual(r["healthy_ratio"], 0.75)
        self.assertEqual(r["wait_p50"], 2)
        self.assertEqual(r["wait_p99"], 100)

    def test_empty(self):
        r = impl.gpu_pool_health([], [])
        self.assertEqual(r["healthy_ratio"], 0.0)
        self.assertIsNone(r["wait_p99"])


if __name__ == "__main__":
    unittest.main()
