import hashlib
import hmac
import unittest

import labkit

impl = labkit.load_impl()

REG = {"registry.local/api:v1": "sha256:aaa", "registry.local/api:v2": "sha256:bbb"}
KEYS = {"release": b"release-key", "old": b"old-key"}


def sign(digest, key):
    return hmac.new(key, digest.encode(), hashlib.sha256).hexdigest()


class Todo1(unittest.TestCase):
    def test_pinned(self):
        r = impl.resolve_image("registry.local/api@sha256:aaa", REG)
        self.assertTrue(r["pinned"])
        self.assertTrue(r["allowed"])
        self.assertEqual(r["digest"], "sha256:aaa")

    def test_tag_not_allowed(self):
        r = impl.resolve_image("registry.local/api:v1", REG)
        self.assertFalse(r["pinned"])
        self.assertFalse(r["allowed"])
        self.assertEqual(r["digest"], "sha256:aaa")

    def test_unknown_digest(self):
        self.assertFalse(impl.resolve_image("registry.local/api@sha256:zzz", REG)["allowed"])


class Todo2(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(impl.verify_signature("sha256:aaa", sign("sha256:aaa", b"release-key"), KEYS), "release")

    def test_wrong_digest(self):
        self.assertIsNone(impl.verify_signature("sha256:bbb", sign("sha256:aaa", b"release-key"), KEYS))

    def test_untrusted(self):
        self.assertIsNone(impl.verify_signature("sha256:aaa", sign("sha256:aaa", b"attacker"), KEYS))
        self.assertIsNone(impl.verify_signature("sha256:aaa", "", KEYS))


class Todo3(unittest.TestCase):
    def test_hardened(self):
        c = {"runAsNonRoot": True, "readOnlyRootFilesystem": True, "allowPrivilegeEscalation": False,
             "seccompProfile": "RuntimeDefault", "capabilities_drop": ["ALL"]}
        self.assertEqual(impl.hardening_findings(c), [])

    def test_default(self):
        f = impl.hardening_findings({})
        self.assertIn("root user", f)
        self.assertIn("seccomp not set", f)
        self.assertNotIn("privileged", f)


if __name__ == "__main__":
    unittest.main()
