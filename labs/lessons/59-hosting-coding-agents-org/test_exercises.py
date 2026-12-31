import unittest

import labkit

impl = labkit.load_impl()

ORDER = ["server", "mdm", "file"]


class Todo1(unittest.TestCase):
    def test_settings(self):
        src = {"mdm": {"valid": True, "settings": {"sandbox": True}}, "file": {"valid": True, "settings": {"sandbox": False, "model": "x"}}}
        r = impl.resolve_settings(src, ORDER)
        self.assertTrue(r["ok"])
        self.assertEqual(r["effective"], {"sandbox": True, "model": "x"})
        self.assertEqual(r["origin"]["sandbox"], "mdm")
        bad = {"mdm": {"valid": False, "settings": {}}, "file": {"valid": True, "settings": {}}}
        r = impl.resolve_settings(bad, ORDER)
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "invalid settings in mdm")


class Todo2(unittest.TestCase):
    def test_sandbox(self):
        self.assertTrue(impl.sandbox_check(True, {"sandbox_enabled": True})["sandboxed"])
        r = impl.sandbox_check(False, {"sandbox_enabled": True, "fail_if_unavailable": False})
        self.assertTrue(r["runs"])
        self.assertFalse(r["sandboxed"])
        self.assertFalse(impl.sandbox_check(False, {"sandbox_enabled": True, "fail_if_unavailable": True})["runs"])
        self.assertEqual(impl.sandbox_check(False, {"sandbox_enabled": False})["reason"], "sandbox disabled")


class Todo3(unittest.TestCase):
    def test_creds(self):
        sessions = [{"id": "s1", "repo": "payments", "credentials": [{"repo": "payments", "ttl_minutes": 30}]},
                    {"id": "s2", "repo": "payments", "credentials": [{"repo": "*", "ttl_minutes": 30}]},
                    {"id": "s3", "repo": "web", "credentials": [{"repo": "web", "ttl_minutes": 43200}]},
                    {"id": "s4", "repo": "web", "credentials": [{"repo": "payments", "ttl_minutes": 10}]}]
        r = impl.credential_scope(sessions)
        self.assertEqual(r["compliant"], ["s1"])
        self.assertEqual(r["violations"]["s2"], ["wildcard credential"])
        self.assertEqual(r["violations"]["s3"], ["long-lived credential"])
        self.assertEqual(r["violations"]["s4"], ["credential for other repo"])
        self.assertAlmostEqual(r["compliant_fraction"], 0.25)


if __name__ == "__main__":
    unittest.main()
