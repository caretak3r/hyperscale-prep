import hashlib
import hmac
import unittest

import labkit

impl = labkit.load_impl()
KEYS = {"release": b"k1"}


def manifest(content, key=b"k1", signed=True):
    d = hashlib.sha256(content).hexdigest()
    return {"sha256": d, "signature": hmac.new(key, d.encode(), hashlib.sha256).hexdigest() if signed else None}


class Todo1(unittest.TestCase):
    def test_ok(self):
        c = b"weights-v1"
        self.assertEqual(impl.verify_weights(c, manifest(c), KEYS), {"ok": True, "reason": "ok"})

    def test_tampered(self):
        c = b"weights-v1"
        self.assertEqual(impl.verify_weights(b"weights-evil", manifest(c), KEYS)["reason"], "checksum_mismatch")

    def test_unsigned(self):
        c = b"weights-v1"
        self.assertEqual(impl.verify_weights(c, manifest(c, signed=False), KEYS)["reason"], "unsigned")

    def test_bad_signature(self):
        c = b"weights-v1"
        self.assertEqual(impl.verify_weights(c, manifest(c, key=b"attacker"), KEYS)["reason"], "bad_signature")


GRANTS = {
    "training": [{"actions": ["put"], "prefix": "staging/"}],
    "promotion": [{"actions": ["get"], "prefix": "staging/"}, {"actions": ["put"], "prefix": "prod/"}],
    "inference": [{"actions": ["get"], "prefix": "prod/"}],
    "notebook": [{"actions": ["get", "list"], "prefix": "staging/dev/"}],
}


class Todo2(unittest.TestCase):
    def test_split(self):
        self.assertTrue(impl.authorize_storage("training", "put", "staging/run1/ckpt", GRANTS))
        self.assertFalse(impl.authorize_storage("training", "put", "prod/model", GRANTS))
        self.assertTrue(impl.authorize_storage("inference", "get", "prod/model", GRANTS))
        self.assertFalse(impl.authorize_storage("inference", "put", "prod/model", GRANTS))

    def test_notebook(self):
        self.assertFalse(impl.authorize_storage("notebook", "list", "prod/", GRANTS))
        self.assertTrue(impl.authorize_storage("notebook", "list", "staging/dev/", GRANTS))

    def test_unknown(self):
        self.assertFalse(impl.authorize_storage("ghost", "get", "prod/model", GRANTS))


class Todo3(unittest.TestCase):
    def test_good(self):
        sha = "abc123"
        r = impl.checkpoint_durable({"key": "prod/model/sha256-" + sha, "sha256": sha, "committed": True, "signature": "s", "object_lock": True, "versioning": True})
        self.assertTrue(r["durable"])
        self.assertTrue(r["immutable"])
        self.assertEqual(r["problems"], [])

    def test_latest(self):
        r = impl.checkpoint_durable({"key": "prod/latest.safetensors", "sha256": "abc123", "committed": True, "signature": "s", "object_lock": False, "versioning": True})
        self.assertTrue(r["durable"])
        self.assertFalse(r["immutable"])
        self.assertIn("mutable key", r["problems"])

    def test_partial(self):
        r = impl.checkpoint_durable({"key": "staging/x", "sha256": "", "committed": False, "signature": None})
        self.assertFalse(r["durable"])
        self.assertIn("not committed", r["problems"])


if __name__ == "__main__":
    unittest.main()
