import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_ports(self):
        self.assertEqual(impl.port_health({"state": "active"})["state"], "healthy")
        self.assertEqual(impl.port_health({"state": "active", "symbol_errors": 500})["state"], "warning")
        self.assertEqual(impl.port_health({"state": "active", "flaps_1h": 7})["state"], "critical")
        self.assertEqual(impl.port_health({"state": "down"})["state"], "critical")


class Todo2(unittest.TestCase):
    def test_congestion(self):
        self.assertEqual(impl.congestion_status({"pfc_pause_rx": 0, "ecn_marked": 100, "packets": 100000, "out_of_sequence": 0})["status"], "ok")
        r = impl.congestion_status({"pfc_pause_rx": 9000, "ecn_marked": 100, "packets": 100000, "out_of_sequence": 0})
        self.assertIn("PFC storm", r["reasons"])
        self.assertIn("PFC without ECN", r["reasons"])
        self.assertIn("packet loss", impl.congestion_status({"packets": 1000, "out_of_sequence": 4})["reasons"])


class Todo3(unittest.TestCase):
    def test_sm(self):
        ok = [{"name": "sm1", "state": "master", "on_compute_node": False}, {"name": "sm2", "state": "standby", "on_compute_node": False}]
        self.assertTrue(impl.sm_status(ok)["ok"])
        two = [dict(ok[0]), {"name": "sm2", "state": "master", "on_compute_node": False}]
        self.assertIn("multiple masters", impl.sm_status(two)["problems"])
        comp = ok + [{"name": "node-opensm", "state": "standby", "on_compute_node": True}]
        self.assertIn("SM on compute node: node-opensm", impl.sm_status(comp)["problems"])
        self.assertIn("no standby", impl.sm_status(ok[:1])["problems"])


if __name__ == "__main__":
    unittest.main()
