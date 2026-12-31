import unittest

import labkit

impl = labkit.load_impl()

POLICY = {"tee": "sim-gpu-tee", "measurements": ["m-good"], "min_firmware": 5, "nonce": "n1"}
GOOD = {"tee": "sim-gpu-tee", "measurement": "m-good", "debug": False, "firmware": 5, "nonce": "n1"}


class Todo1(unittest.TestCase):
    def test_good(self):
        self.assertEqual(impl.verify_evidence(GOOD, POLICY), [])

    def test_failures(self):
        bad = {"tee": "cpu", "measurement": "m-evil", "debug": True, "firmware": 4, "nonce": "old"}
        self.assertEqual(impl.verify_evidence(bad, POLICY),
                         ["tee-mismatch", "debug-enabled", "unknown-measurement", "firmware-too-old", "nonce-mismatch"])


class Todo2(unittest.TestCase):
    def test_release(self):
        self.assertEqual(impl.release_key(GOOD, POLICY, "wrapped"), "wrapped")
        self.assertIsNone(impl.release_key(dict(GOOD, debug=True), POLICY, "wrapped"))


class Todo3(unittest.TestCase):
    def test_overhead(self):
        self.assertAlmostEqual(impl.attest_overhead_s(80, 3, 2), 85)


class Todo4(unittest.TestCase):
    def test_reattest(self):
        self.assertFalse(impl.reattest_due(0, 100, 3600, "none"))
        self.assertTrue(impl.reattest_due(0, 3600, 3600, "none"))
        self.assertTrue(impl.reattest_due(0, 10, 3600, "driver-update"))


if __name__ == "__main__":
    unittest.main()
