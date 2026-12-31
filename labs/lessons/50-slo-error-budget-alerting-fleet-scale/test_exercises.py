import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_budget(self):
        r = impl.error_budget(0.999, 1000000, 500)
        self.assertAlmostEqual(r["budget_events"], 1000)
        self.assertAlmostEqual(r["consumed_fraction"], 0.5)
        self.assertAlmostEqual(r["burn_rate"], 0.5)
        r = impl.error_budget(0.999, 1000000, 14000)
        self.assertAlmostEqual(r["burn_rate"], 14)


RULES = [{"name": "page_fast", "long": "1h", "short": "5m", "threshold": 14.4},
         {"name": "ticket_slow", "long": "3d", "short": "6h", "threshold": 1}]


class Todo2(unittest.TestCase):
    def test_alert(self):
        self.assertEqual(impl.multiwindow_alert({"1h": 20, "5m": 18, "3d": 0.5, "6h": 0.5}, RULES), ["page_fast"])
        self.assertEqual(impl.multiwindow_alert({"1h": 20, "5m": 0.2, "3d": 0.5, "6h": 0.5}, RULES), [])
        self.assertIn("missing_data", impl.multiwindow_alert({"1h": None, "5m": None, "3d": 0.5, "6h": 0.5}, RULES))


class Todo3(unittest.TestCase):
    def test_group(self):
        alerts = [{"alertname": "TTFTBurn", "service": "infer", "region": "us", "pod": "p%d" % i} for i in range(50)]
        self.assertEqual(impl.group_pages(alerts, ["alertname", "service", "region", "pod"]), 50)
        self.assertEqual(impl.group_pages(alerts, ["alertname", "service", "region"]), 1)


if __name__ == "__main__":
    unittest.main()
