import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_quality(self):
        recs = [{"label": "a", "reviewed": "a"}, {"label": "a", "reviewed": "b"}, {"label": "x", "reviewed": None}]
        self.assertAlmostEqual(impl.label_quality(recs), 0.5)
        self.assertEqual(impl.label_quality([]), 1.0)


class Todo2(unittest.TestCase):
    def test_filter(self):
        recs = [{"source": "s1"}] * 3 + [{"source": "s2"}]
        kept, dropped = impl.poison_filter(recs, 2)
        self.assertEqual(len(kept), 3)
        self.assertEqual(dropped, {"s1": 1})


class Todo3(unittest.TestCase):
    def test_trigger(self):
        self.assertTrue(impl.should_retrain(1000, 0.0, 1000, 0.2))
        self.assertTrue(impl.should_retrain(10, 0.3, 1000, 0.2))
        self.assertFalse(impl.should_retrain(10, 0.1, 1000, 0.2))


class Todo4(unittest.TestCase):
    def test_promote(self):
        self.assertEqual(impl.promote(0.91, 0.90, 0.005, True), "promote")
        self.assertEqual(impl.promote(0.95, 0.90, 0.005, False), "keep-champion")
        self.assertEqual(impl.promote(0.901, 0.90, 0.005, True), "keep-champion")


if __name__ == "__main__":
    unittest.main()
