import unittest

import labkit

impl = labkit.load_impl()

GOOD = {"name": "app", "privileged": False, "allowPrivilegeEscalation": False, "runAsNonRoot": True,
        "capabilities_add": [], "capabilities_drop": ["ALL"], "seccompProfile": "RuntimeDefault", "readOnlyRootFilesystem": True}


class Todo1(unittest.TestCase):
    def test_good(self):
        self.assertEqual(impl.pss_restricted_violations({"containers": [dict(GOOD)]}), [])

    def test_bad(self):
        bad = dict(GOOD, privileged=True, runAsNonRoot=False)
        v = impl.pss_restricted_violations({"hostNetwork": True, "containers": [bad]})
        self.assertIn("pod: hostNetwork", v)
        self.assertIn("app: privileged", v)
        self.assertIn("app: runAsNonRoot", v)

    def test_defaults_are_insecure(self):
        v = impl.pss_restricted_violations({"containers": [{"name": "x"}]})
        self.assertIn("x: allowPrivilegeEscalation", v)
        self.assertIn("x: seccompProfile", v)
        self.assertIn("x: capabilities", v)


class Todo2(unittest.TestCase):
    def test_ci(self):
        role = {"name": "ci", "rules": [{"apiGroups": ["rbac.authorization.k8s.io"], "resources": ["clusterrolebindings"], "verbs": ["create"]}]}
        self.assertEqual(impl.rbac_risks(role), ["rbac write"])

    def test_admin(self):
        role = {"name": "admin", "rules": [{"apiGroups": ["*"], "resources": ["*"], "verbs": ["*"]}]}
        r = impl.rbac_risks(role)
        self.assertIn("wildcard", r)
        self.assertIn("secrets read", r)
        self.assertIn("rbac write", r)

    def test_escalate(self):
        role = {"name": "e", "rules": [{"apiGroups": ["rbac.authorization.k8s.io"], "resources": ["clusterroles"], "verbs": ["escalate"]}]}
        self.assertIn("privilege escalation verb", impl.rbac_risks(role))

    def test_readonly(self):
        role = {"name": "ro", "rules": [{"apiGroups": [""], "resources": ["pods"], "verbs": ["get", "list"]}]}
        self.assertEqual(impl.rbac_risks(role), [])


class Todo3(unittest.TestCase):
    def test_up(self):
        self.assertEqual(impl.webhook_outcome(True, "Fail", False), {"admitted": False, "checked": True})
        self.assertEqual(impl.webhook_outcome(True, "Ignore", True), {"admitted": True, "checked": True})

    def test_down(self):
        self.assertEqual(impl.webhook_outcome(False, "Fail", False), {"admitted": False, "checked": False})
        self.assertEqual(impl.webhook_outcome(False, "Ignore", False), {"admitted": True, "checked": False})


if __name__ == "__main__":
    unittest.main()
