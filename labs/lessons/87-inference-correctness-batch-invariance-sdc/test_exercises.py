import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_split(self):
        vals = [1.0, 2.0, 0.5, 3.0, 0.25]
        self.assertAlmostEqual(impl.reduce_split(vals, 1), sum(vals))
        # float32 accumulation: 2**24 + 1 rounds back to 2**24
        self.assertEqual(impl.reduce_split([2.0 ** 24, 1.0], 1), 2.0 ** 24)
        self.assertEqual(impl.reduce_split([1.0, 2.0, 3.0], 3), 6.0)

    def test_bad(self):
        with self.assertRaises(ValueError):
            impl.reduce_split([1.0], 0)


class Todo2(unittest.TestCase):
    def test_invariant(self):
        vals = [0.1 * i for i in range(50)]
        self.assertEqual(impl.invariant_reduce(vals), impl.reduce_split(vals, 4))


class Todo3(unittest.TestCase):
    def test_drift(self):
        self.assertFalse(impl.drift_detected([1.0, 2.0], [1.001, 2.0], 0.01))
        self.assertTrue(impl.drift_detected([1.0, 2.0], [1.0, 2.5], 0.01))

    def test_len(self):
        with self.assertRaises(ValueError):
            impl.drift_detected([1.0], [1.0, 2.0], 0.1)


class Todo4(unittest.TestCase):
    def test_recurrence(self):
        self.assertEqual(impl.quarantine_decision(["ok", "bad"], 2, 5, 0), "keep")
        self.assertEqual(impl.quarantine_decision(["ok", "bad", "bad"], 2, 5, 0), "quarantine")
        self.assertEqual(impl.quarantine_decision(["bad", "bad"], 2, 5, 5), "hold")
        self.assertEqual(impl.quarantine_decision([], 2, 5, 0), "keep")


if __name__ == "__main__":
    unittest.main()
