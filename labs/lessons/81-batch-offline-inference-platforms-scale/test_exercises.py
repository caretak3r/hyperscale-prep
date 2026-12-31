import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_ratio(self):
        self.assertAlmostEqual(impl.deadline_ratio(1000, 100, 20), 0.5)
        self.assertAlmostEqual(impl.deadline_ratio(1000, 100, 5), 2.0)

    def test_bad(self):
        with self.assertRaises(ValueError):
            impl.deadline_ratio(1, 0, 1)


class Todo2(unittest.TestCase):
    def test_waste(self):
        self.assertAlmostEqual(impl.preemption_waste(6, 100), 0.06)

    def test_bad(self):
        with self.assertRaises(ValueError):
            impl.preemption_waste(1, 0)


class Todo3(unittest.TestCase):
    def test_done(self):
        self.assertEqual(impl.poison_pill({"retries": 0, "output_tokens": 50, "finished": True, "oom": False}, 3, 32768), "done")

    def test_retry(self):
        self.assertEqual(impl.poison_pill({"retries": 1, "output_tokens": 50, "finished": False, "oom": False}, 3, 32768), "retry")

    def test_quarantine(self):
        self.assertEqual(impl.poison_pill({"retries": 3, "output_tokens": 50, "finished": False, "oom": False}, 3, 32768), "quarantine")
        self.assertEqual(impl.poison_pill({"retries": 0, "output_tokens": 5, "finished": False, "oom": True}, 3, 32768), "quarantine")
        self.assertEqual(impl.poison_pill({"retries": 0, "output_tokens": 32768, "finished": False, "oom": False}, 3, 32768), "quarantine")


class Todo4(unittest.TestCase):
    def test_dedupe(self):
        rows = [{"batch_id": "b", "custom_id": "2", "attempt": 1}, {"batch_id": "b", "custom_id": "1", "attempt": 1},
                {"batch_id": "b", "custom_id": "2", "attempt": 2}]
        out = impl.dedupe(rows)
        self.assertEqual([(r["custom_id"], r["attempt"]) for r in out], [("1", 1), ("2", 2)])


class Todo5(unittest.TestCase):
    def test_key(self):
        self.assertEqual(impl.cache_key("t1", "abc", [1, 2, 3]), "t1:abc:3")
        self.assertNotEqual(impl.cache_key("t1", "abc", [1]), impl.cache_key("t2", "abc", [1]))

    def test_empty_salt(self):
        with self.assertRaises(ValueError):
            impl.cache_key("", "abc", [1])


if __name__ == "__main__":
    unittest.main()
