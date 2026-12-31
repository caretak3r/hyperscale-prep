import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_flops(self):
        self.assertEqual(impl.attention_flops(100, 2, 4), 2 * 10000 * 4 * 2)
        self.assertEqual(impl.attention_flops(200, 2, 4), 4 * impl.attention_flops(100, 2, 4))

    def test_bad(self):
        with self.assertRaises(ValueError):
            impl.attention_flops(0, 2, 4)


class Todo2(unittest.TestCase):
    def test_route(self):
        self.assertEqual(impl.route_by_length(32768), "interactive")
        self.assertEqual(impl.route_by_length(32769), "long-prefill")
        self.assertEqual(impl.route_by_length(2000), "interactive")


class Todo3(unittest.TestCase):
    def test_chunks(self):
        self.assertEqual(impl.chunk_schedule(2500, 1000), [1000, 1000, 500])
        self.assertEqual(impl.chunk_schedule(512, 2048), [512])

    def test_bad(self):
        with self.assertRaises(ValueError):
            impl.chunk_schedule(10, 0)


class Todo4(unittest.TestCase):
    def test_admit(self):
        self.assertTrue(impl.admit_by_kv(50, 30, 100, 0.1))
        self.assertFalse(impl.admit_by_kv(50, 41, 100, 0.1))
        self.assertTrue(impl.admit_by_kv(50, 41, 100, 0.0))


class Todo5(unittest.TestCase):
    def test_ulysses(self):
        self.assertFalse(impl.ulysses_ok(8, 16))
        self.assertTrue(impl.ulysses_ok(8, 8))
        self.assertTrue(impl.ulysses_ok(8, 4))


if __name__ == "__main__":
    unittest.main()
