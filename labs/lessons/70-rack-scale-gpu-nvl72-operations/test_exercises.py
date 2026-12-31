import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_domain(self):
        trays = [{"id": "t%d" % i, "gpus": 4, "healthy": True, "schedulable": True} for i in range(18)]
        trays[3]["healthy"] = False
        trays[5]["schedulable"] = False
        r = impl.domain_health(trays, [{"id": "sw1", "healthy": True}])
        self.assertEqual(r["healthy_trays"], 16)
        self.assertEqual(r["schedulable_gpus"], 64)
        self.assertTrue(r["fabric_ok"])
        r = impl.domain_health(trays, [{"id": "sw1", "healthy": False}])
        self.assertEqual(r["unhealthy_switches"], ["sw1"])
        self.assertFalse(r["fabric_ok"])


class Todo2(unittest.TestCase):
    def test_place(self):
        racks = [{"id": "r1", "free_gpus": 72, "fabric_ok": True}, {"id": "r2", "free_gpus": 32, "fabric_ok": False}]
        r = impl.place_jobs([{"id": "big", "gpus": 64}, {"id": "small", "gpus": 4}, {"id": "mid", "gpus": 16}], racks)
        self.assertEqual(r["placed"]["big"], "r1")
        self.assertEqual(r["placed"]["small"], "r2")
        self.assertIn("mid", r["unplaced"])


class Todo3(unittest.TestCase):
    def test_power(self):
        ok = {"power_kw": 90, "power_limit_kw": 120, "inlet_c": 25, "coolant_flow_lpm": 100, "min_flow_lpm": 80}
        self.assertEqual(impl.power_cooling(ok)["status"], "ok")
        self.assertEqual(impl.power_cooling(dict(ok, inlet_c=35))["actions"], ["throttle"])
        self.assertEqual(impl.power_cooling(dict(ok, leak_detected=True))["status"], "critical")
        self.assertEqual(impl.power_cooling(dict(ok, power_kw=118))["actions"], ["power cap"])


if __name__ == "__main__":
    unittest.main()
