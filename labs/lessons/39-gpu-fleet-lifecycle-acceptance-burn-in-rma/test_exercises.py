import unittest

import labkit

impl = labkit.load_impl()

GOOD = {"diagnostics_passed": True, "memory_errors": 0, "pcie_link_ok": True, "burn_in_hours": 48, "nccl_busbw_ratio": 0.97, "xid_during_burn_in": 0}


class Todo1(unittest.TestCase):
    def test_accept(self):
        self.assertEqual(impl.acceptance(GOOD)["verdict"], "accept")

    def test_reject(self):
        r = impl.acceptance(dict(GOOD, nccl_busbw_ratio=0.6))
        self.assertEqual(r["verdict"], "reject")
        self.assertIn("fabric bandwidth low", r["reasons"])

    def test_incomplete(self):
        self.assertEqual(impl.acceptance(dict(GOOD, nccl_busbw_ratio=None))["verdict"], "incomplete")
        self.assertEqual(impl.acceptance(dict(GOOD, burn_in_hours=4))["verdict"], "incomplete")


class Todo2(unittest.TestCase):
    def test_tuple(self):
        m = [{"driver": "550.90", "fabric_manager": "550.90", "firmware": "1.2", "kernel": "6.5"}]
        self.assertTrue(impl.tuple_compatible({"driver": "550.90", "fabric_manager": "550.90", "firmware": "1.2", "kernel": "6.5"}, m))
        self.assertFalse(impl.tuple_compatible({"driver": "550.90", "fabric_manager": "545.23", "firmware": "1.2", "kernel": "6.5"}, m))


class Todo3(unittest.TestCase):
    def test_waves(self):
        nodes = ["n%d" % i for i in range(10)]
        w = impl.rollout_waves(nodes, 2, {2: 1}, 0.05)
        self.assertEqual([x["status"] for x in w], ["done", "done", "paused", "not_started", "not_started"])
        w = impl.rollout_waves(nodes, 2, {}, 0.05)
        self.assertTrue(all(x["status"] == "done" for x in w))


if __name__ == "__main__":
    unittest.main()
