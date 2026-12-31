import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_download(self):
        self.assertAlmostEqual(impl.download_seconds(10, 8), 10.0)
        self.assertAlmostEqual(impl.download_seconds(10, 8, 2), 20.0)

    def test_bad(self):
        with self.assertRaises(ValueError):
            impl.download_seconds(1, 0)


class Todo2(unittest.TestCase):
    def test_cold(self):
        self.assertAlmostEqual(impl.cold_start_seconds(10, "registry", 8, 4, 5), 42.0)
        self.assertAlmostEqual(impl.cold_start_seconds(10, "peer", 8, 2, 5), 22.0)


class Todo3(unittest.TestCase):
    def test_waves(self):
        self.assertEqual(impl.plan_waves(10, 4, 10), [4, 4, 2])
        self.assertEqual(impl.plan_waves(10, 8, 3), [3, 3, 3, 1])

    def test_bad(self):
        with self.assertRaises(ValueError):
            impl.plan_waves(3, 0, 1)


class Todo4(unittest.TestCase):
    def test_verify(self):
        m = {"signer": "release", "signature_ok": True, "files": {"a": "1", "b": "2", "c": "3"}}
        self.assertEqual(impl.verify_artifact(m, {"a": "1", "b": "2", "c": "3"}, {"release"}), [])
        bad = dict(m, signer="someone", signature_ok=False)
        self.assertEqual(impl.verify_artifact(bad, {"a": "1", "b": "9"}, {"release"}),
                         ["untrusted-signer", "bad-signature", "digest-mismatch:b", "missing:c"])


if __name__ == "__main__":
    unittest.main()
