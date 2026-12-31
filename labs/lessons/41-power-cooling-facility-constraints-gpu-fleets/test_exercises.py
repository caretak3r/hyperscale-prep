import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_rack(self):
        r = impl.rack_power({"draw_kw": 30, "budget_kw": 40, "feed_a_capacity_kw": 40, "feed_b_capacity_kw": 40})
        self.assertAlmostEqual(r["utilization"], 0.75)
        self.assertFalse(r["over_budget"])
        self.assertTrue(r["feed_redundant"])
        r = impl.rack_power({"draw_kw": 30, "budget_kw": 40, "feed_a_capacity_kw": 25, "feed_b_capacity_kw": 40})
        self.assertFalse(r["feed_redundant"])
        self.assertTrue(impl.rack_power({"draw_kw": 45, "budget_kw": 40, "feed_a_capacity_kw": 50, "feed_b_capacity_kw": 50})["over_budget"])


class Todo2(unittest.TestCase):
    def test_headroom(self):
        h = impl.thermal_headroom(70, 75)
        self.assertEqual(h["status"], "ok")
        h = impl.thermal_headroom(70, 92)
        self.assertEqual(h["limiting"], "memory")
        self.assertEqual(h["status"], "warning")
        self.assertEqual(impl.thermal_headroom(91, 80)["status"], "throttling")


class Todo3(unittest.TestCase):
    def test_causes(self):
        self.assertEqual(impl.throttle_cause({"clocks_throttle_reasons": [], "power_limit_w": 350}, 350), [])
        c = impl.throttle_cause({"clocks_throttle_reasons": ["sw_power_cap"], "power_limit_w": 250}, 350)
        self.assertEqual(c, ["power cap", "stale power limit"])
        self.assertEqual(impl.throttle_cause({"clocks_throttle_reasons": ["hw_thermal_slowdown"], "power_limit_w": 350}, 350), ["thermal"])


if __name__ == "__main__":
    unittest.main()
