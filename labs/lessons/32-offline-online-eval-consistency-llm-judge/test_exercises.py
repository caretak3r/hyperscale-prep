import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_kappa(self):
        a = ["good"] * 8 + ["bad"] * 2
        b = ["good"] * 7 + ["bad"] + ["good"] + ["bad"]
        n = 10
        po = sum(x == y for x, y in zip(a, b)) / n
        pe = (a.count("good") / n) * (b.count("good") / n) + (a.count("bad") / n) * (b.count("bad") / n)
        self.assertAlmostEqual(impl.cohen_kappa(a, b), (po - pe) / (1 - pe))
        self.assertAlmostEqual(impl.cohen_kappa(a, a), 1.0)


class Todo2(unittest.TestCase):
    def test_status(self):
        r = impl.consistency({"v1": 0.80, "v2": 0.84, "v3": 0.7}, {"v1": 0.79, "v2": 0.76, "v4": 0.5})
        self.assertEqual(r["v1"]["status"], "consistent")
        self.assertEqual(r["v2"]["status"], "offline_optimistic")
        self.assertEqual(r["v3"]["status"], "missing")
        self.assertEqual(r["v4"]["status"], "missing")


class Todo3(unittest.TestCase):
    def test_cache(self):
        cache = {("p1", "c1", "j1", "r1"): 0.9}
        self.assertEqual(impl.cache_lookup(cache, {"prompt_digest": "p1", "candidate": "c1", "judge_digest": "j1", "rubric": "r1"})["score"], 0.9)
        self.assertEqual(impl.cache_lookup(cache, {"candidate": "c1", "judge_digest": "j1", "rubric": "r1"})["reason"], "missing_key_field")
        self.assertEqual(impl.cache_lookup(cache, {"prompt_digest": "p2", "candidate": "c1", "judge_digest": "j1", "rubric": "r1"})["reason"], "miss")


if __name__ == "__main__":
    unittest.main()
