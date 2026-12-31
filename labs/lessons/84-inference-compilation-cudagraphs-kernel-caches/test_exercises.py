import unittest

import labkit

impl = labkit.load_impl()
POW2 = [1, 2, 4, 8, 16, 32, 64, 128]


class Todo1(unittest.TestCase):
    def test_pad(self):
        self.assertEqual(impl.pad_to_bucket(35, POW2), 64)
        self.assertEqual(impl.pad_to_bucket(32, POW2), 32)

    def test_none(self):
        with self.assertRaises(ValueError):
            impl.pad_to_bucket(200, POW2)


class Todo2(unittest.TestCase):
    def test_waste(self):
        self.assertAlmostEqual(impl.padding_waste(35, POW2), 29 / 64)
        self.assertAlmostEqual(impl.padding_waste(64, POW2), 0.0)


class Todo3(unittest.TestCase):
    def test_modes(self):
        self.assertAlmostEqual(impl.decode_step_ms(12, 400, 10, "eager"), 16.0)
        self.assertAlmostEqual(impl.decode_step_ms(12, 400, 10, "graph"), 12.03)

    def test_bad(self):
        with self.assertRaises(ValueError):
            impl.decode_step_ms(12, 400, 10, "fast")


class Todo4(unittest.TestCase):
    def test_mounts(self):
        mounts = [{"path": "/cache/inductor", "shared": True, "read_only": True},
                  {"path": "/cache/triton", "shared": True, "read_only": False},
                  {"path": "/tmp/local", "shared": False, "read_only": False}]
        self.assertEqual(impl.cache_violations(mounts), ["/cache/triton"])


if __name__ == "__main__":
    unittest.main()
