import unittest

import labkit

impl = labkit.load_impl()

FE = "spiffe://cluster.local/ns/app/sa/frontend"
DBG = "spiffe://cluster.local/ns/app/sa/debug"
POLICIES = [{"ns": "models", "allow": [FE]}]


class Todo1(unittest.TestCase):
    def test_strict(self):
        self.assertEqual(impl.mtls_accept("STRICT", True, True), "ACCEPT")
        self.assertEqual(impl.mtls_accept("STRICT", False, False), "REJECT")

    def test_permissive(self):
        self.assertEqual(impl.mtls_accept("PERMISSIVE", False, False), "ACCEPT")
        self.assertEqual(impl.mtls_accept("PERMISSIVE", True, True), "ACCEPT")

    def test_disable(self):
        self.assertEqual(impl.mtls_accept("DISABLE", True, True), "REJECT")


class Todo2(unittest.TestCase):
    def test_allowed(self):
        self.assertEqual(impl.authz_decision(FE, POLICIES, "models"), "ALLOW")

    def test_denied(self):
        self.assertEqual(impl.authz_decision(DBG, POLICIES, "models"), "DENY")
        self.assertEqual(impl.authz_decision(None, POLICIES, "models"), "DENY")

    def test_no_policy(self):
        self.assertEqual(impl.authz_decision(DBG, POLICIES, "app"), "ALLOW")


class Todo3(unittest.TestCase):
    def test_states(self):
        self.assertEqual(impl.cert_status(100, 0, 3600), "ok")
        self.assertEqual(impl.cert_status(3000, 0, 3600), "rotation_overdue")
        self.assertEqual(impl.cert_status(3600, 0, 3600), "expired")


if __name__ == "__main__":
    unittest.main()
