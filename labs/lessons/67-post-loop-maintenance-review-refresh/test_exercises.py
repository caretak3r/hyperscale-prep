import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_schedule(self):
        cards = [{"id": "a", "due": 0, "interval": 4, "ease": 2.5, "lapses": 0, "grade": "good"},
                 {"id": "b", "due": 0, "interval": 4, "ease": 2.5, "lapses": 3, "grade": "again"},
                 {"id": "c", "due": 5, "interval": 2, "ease": 2.5, "lapses": 0}]
        r = impl.schedule_reviews(cards, 0)
        by = {c["id"]: c for c in r["cards"]}
        self.assertEqual(by["a"]["interval"], 10)
        self.assertEqual(by["a"]["due"], 10)
        self.assertEqual(by["b"]["lapses"], 4)
        self.assertEqual(by["b"]["due"], 1)
        self.assertEqual(by["c"]["due"], 5)
        self.assertEqual(r["reviewed"], ["a", "b"])
        self.assertEqual(r["leeches"], ["b"])


class Todo2(unittest.TestCase):
    def test_rerun(self):
        self.assertTrue(impl.rerun_status([{"day": 2, "score": 75, "gate": 3}, {"day": 9, "score": 80, "gate": 4}])["exit"])
        self.assertEqual(impl.rerun_status([{"day": 2, "score": 75, "gate": 3}, {"day": 4, "score": 80, "gate": 4}])["reason"], "passes too close together")
        self.assertEqual(impl.rerun_status([{"day": 2, "score": 75, "gate": 2}, {"day": 9, "score": 80, "gate": 4}])["reason"], "fewer than two passes")


class Todo3(unittest.TestCase):
    def test_facts(self):
        facts = [{"id": "k8s", "verified_day": 100, "source": "release"}, {"id": "cve", "verified_day": 0, "source": "nvd"},
                 {"id": "gpu", "verified_day": None, "source": "vendor"}, {"id": "x", "verified_day": 100, "source": None}]
        r = impl.fact_audit(facts, 120)
        self.assertEqual(r["stale"], ["cve"])
        self.assertEqual(r["unverified"], ["gpu"])
        self.assertEqual(r["unsourced"], ["x"])
        self.assertEqual(r["fresh"], ["k8s"])
        self.assertFalse(r["ok"])


if __name__ == "__main__":
    unittest.main()
