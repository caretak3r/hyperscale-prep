import unittest

import labkit

impl = labkit.load_impl()

OK = ["powered_on", "dhcp_ok", "boot_ok", "image_written", "firmware_updated", "bmc_back", "joined", "gpus_found"]


class Todo1(unittest.TestCase):
    def test_ready(self):
        r = impl.provision({"events": OK, "gpus_found": 8, "gpus_expected": 8})
        self.assertEqual(r["state"], "ready")
        self.assertIn("waiting_bmc", r["history"])

    def test_gpu_mismatch(self):
        r = impl.provision({"events": OK, "gpus_found": 7, "gpus_expected": 8})
        self.assertEqual(r["state"], "failed")
        self.assertEqual(r["reason"], "gpu count mismatch")

    def test_boot_failures(self):
        ev = ["powered_on", "dhcp_timeout", "boot_timeout", "dhcp_timeout", "dhcp_timeout"]
        r = impl.provision({"events": ev}, 3)
        self.assertEqual(r["state"], "failed")
        self.assertEqual(r["reason"], "boot attempts exceeded")


class Todo2(unittest.TestCase):
    def test_capacity(self):
        self.assertEqual(impl.boot_capacity(128, 64)["failed"], 64)
        self.assertEqual(impl.boot_capacity(128, 64, 32)["failed"], 0)
        self.assertEqual(impl.boot_capacity(128, 64, 80)["failed"], 16)


class Todo3(unittest.TestCase):
    def test_stats(self):
        nodes = [{"power_on_min": 0, "ready_min": 30, "manual_intervention": False},
                 {"power_on_min": 0, "ready_min": 45, "manual_intervention": True},
                 {"power_on_min": 0, "ready_min": None, "manual_intervention": True}]
        s = impl.rack_stats(nodes)
        self.assertEqual(s["not_ready"], 1)
        self.assertAlmostEqual(s["first_time_right"], 1 / 3)
        self.assertIn(s["p50"], (30, 45))


if __name__ == "__main__":
    unittest.main()
