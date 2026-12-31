import unittest

import labkit

impl = labkit.load_impl()

CL = [{"name": "c1", "labels": {"env": "prod", "ring": "1"}}, {"name": "c2", "labels": {"env": "prod", "ring": "2"}},
      {"name": "c3", "labels": {"env": "staging", "ring": "1"}}]


class Todo1(unittest.TestCase):
    def test_generate(self):
        r = impl.generate_apps(CL, {"env": "prod"})
        self.assertEqual(r["apps"], ["app-c1", "app-c2"])
        r = impl.generate_apps(CL, {"env": "production"}, previous_apps=["app-c1", "app-c2"])
        self.assertEqual(r["deleted"], ["app-c1", "app-c2"])
        self.assertTrue(r["mass_deletion"])
        r = impl.generate_apps(CL, {"env": "production"}, previous_apps=["app-c1", "app-c2"], prune=False)
        self.assertEqual(r["deleted"], [])
        self.assertEqual(r["orphaned"], ["app-c1", "app-c2"])


class Todo2(unittest.TestCase):
    def test_drift(self):
        d = {"deploy": {"replicas": 3}, "svc": {"port": 80}, "cm": {"a": 1}}
        l = {"deploy": {"replicas": 5}, "svc": {"port": 80}, "extra": {}}
        r = impl.detect_drift(d, l)
        self.assertEqual(r["drifted"], ["deploy"])
        self.assertEqual(r["missing"], ["cm"])
        self.assertEqual(r["extra"], ["extra"])
        self.assertFalse(r["in_sync"])
        self.assertTrue(impl.detect_drift(d, d)["in_sync"])


class Todo3(unittest.TestCase):
    def test_promote(self):
        ok = {"synced": True, "healthy": True, "error_rate": 0.001, "p99_ms": 400}
        bad = dict(ok, error_rate=0.05)
        r = impl.promote(["r1", "r2", "r3"], {"r1": ok, "r2": bad, "r3": ok})
        self.assertEqual(r["deployed"], ["r1", "r2"])
        self.assertEqual(r["halted_after"], "r2")
        self.assertEqual(r["reasons"]["r2"], ["error rate"])
        r = impl.promote(["r1", "r2", "r3"], {"r1": ok, "r2": ok, "r3": ok})
        self.assertEqual(r["deployed"], ["r1", "r2", "r3"])
        self.assertIsNone(r["halted_after"])


if __name__ == "__main__":
    unittest.main()
