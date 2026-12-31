import math
import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_grade(self):
        self.assertEqual(impl.grade({"status": "pass"}), (1.0, "pass"))
        self.assertEqual(impl.grade({"status": "fail"}), (0.0, "fail"))
        self.assertEqual(impl.grade({"status": "error"}), (None, "error"))
        with self.assertRaises(ValueError):
            impl.grade({"status": "maybe"})


class Todo2(unittest.TestCase):
    def test_hack(self):
        self.assertTrue(impl.hack_detected("42", "42", True))
        self.assertFalse(impl.hack_detected("42", "42", False))
        self.assertFalse(impl.hack_detected("41", "42", True))


class Todo3(unittest.TestCase):
    def test_gap(self):
        self.assertAlmostEqual(impl.reward_gap(0.9, 0.7), 0.2)


class Todo4(unittest.TestCase):
    def test_weight(self):
        self.assertAlmostEqual(impl.importance_weight(-1.0, -1.0, 2.0), 1.0)
        self.assertAlmostEqual(impl.importance_weight(0.0, -5.0, 2.0), 2.0)
        self.assertAlmostEqual(impl.importance_weight(-5.0, 0.0, 2.0), 0.5)
        with self.assertRaises(ValueError):
            impl.importance_weight(0, 0, 1)


if __name__ == "__main__":
    unittest.main()
