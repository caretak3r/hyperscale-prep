import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_digest(self):
        a = {"weights": "w1", "prompt": "p1", "tools": "t1"}
        b = {"tools": "t1", "prompt": "p1", "weights": "w1"}
        self.assertEqual(impl.bundle_digest(a), impl.bundle_digest(b))
        self.assertNotEqual(impl.bundle_digest(a), impl.bundle_digest(dict(a, prompt="p2")))


class Todo2(unittest.TestCase):
    def test_gate(self):
        champ = {"en": 0.90, "de": 0.88}
        self.assertEqual(impl.gate({"en": 0.91, "de": 0.88}, champ, ["en", "de"], 0.01), "promote")
        self.assertEqual(impl.gate({"en": 0.95, "de": 0.80}, champ, ["en", "de"], 0.01), "block")
        self.assertEqual(impl.gate({"en": 0.95}, champ, ["en", "de"], 0.01), "block")


class Todo3(unittest.TestCase):
    def test_alias(self):
        self.assertEqual(impl.resolve_alias({"champion-eu": "sha256:abc"}, "champion-eu"), "sha256:abc")
        with self.assertRaises(KeyError):
            impl.resolve_alias({}, "champion-eu")


class Todo4(unittest.TestCase):
    def test_rollback(self):
        hist = ["d1", "d2", "d3", "d4"]
        self.assertEqual(impl.rollback_target(hist, "d4", set()), "d3")
        self.assertEqual(impl.rollback_target(hist, "d4", {"d3"}), "d2")
        self.assertIsNone(impl.rollback_target(["d4"], "d4", set()))


if __name__ == "__main__":
    unittest.main()
