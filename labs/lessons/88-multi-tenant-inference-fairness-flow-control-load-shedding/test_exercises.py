import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_drr(self):
        queues = {"a": [300, 100], "b": [50, 50]}
        deficits = {}
        served = impl.deficit_pick(queues, deficits, 100)
        self.assertEqual([t for t, _ in served], ["b", "b"])
        self.assertEqual(queues["a"], [300, 100])
        served = []
        for _ in range(3):
            served += impl.deficit_pick(queues, deficits, 100)
        self.assertIn(("a", 300), served)
        self.assertEqual(queues["a"], [])


class Todo2(unittest.TestCase):
    def test_admit(self):
        self.assertEqual(impl.admit(10, 50, 100, 1000), "admit")
        self.assertEqual(impl.admit(10, 150, 100, 1000), "reject-tenant")
        self.assertEqual(impl.admit(2000, 50, 100, 1000), "shed")
        self.assertEqual(impl.admit(2000, 150, 100, 1000), "reject-tenant")


class Todo3(unittest.TestCase):
    def test_shed(self):
        reqs = [{"id": "old-low", "priority": 2, "age_s": 30}, {"id": "new-low", "priority": 2, "age_s": 1},
                {"id": "high", "priority": 0, "age_s": 0}]
        self.assertEqual(impl.shed_order(reqs), ["new-low", "old-low", "high"])


class Todo4(unittest.TestCase):
    def test_jain(self):
        self.assertAlmostEqual(impl.fairness_index([10, 10, 10]), 1.0)
        self.assertAlmostEqual(impl.fairness_index([10, 0]), 0.5)
        self.assertEqual(impl.fairness_index([]), 1.0)


if __name__ == "__main__":
    unittest.main()
