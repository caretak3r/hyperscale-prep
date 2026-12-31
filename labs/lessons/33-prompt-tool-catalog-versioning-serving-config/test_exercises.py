import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_canonical(self):
        a = {"prompt": "hi", "config": {"t": 0.2, "max": 10}}
        b = {"config": {"max": 10, "t": 0.2}, "prompt": "hi"}
        self.assertEqual(impl.bundle_digest(a), impl.bundle_digest(b))
        self.assertEqual(len(impl.bundle_digest(a)), 64)
        c = dict(a, prompt="hi!")
        self.assertNotEqual(impl.bundle_digest(a), impl.bundle_digest(c))


class Todo2(unittest.TestCase):
    def test_drift(self):
        pods = [{"pod": "a-1", "cell": "a", "running_digest": "d1"}, {"pod": "a-2", "cell": "a", "running_digest": "d0"},
                {"pod": "b-1", "cell": "b", "running_digest": "d1"}]
        r = impl.drift_report(pods, {"a": "d1"})
        self.assertEqual(r["drifted"], ["a-2", "b-1"])
        self.assertEqual(r["unresolved_cells"], ["b"])
        self.assertAlmostEqual(r["drift_ratio"], 2 / 3)


H = [{"release": "r1", "weights_digest": "w1", "bundle_digest": "b1"},
     {"release": "r2", "weights_digest": "w2", "bundle_digest": "b2"}]


class Todo3(unittest.TestCase):
    def test_rollback(self):
        p = impl.rollback_plan(H, "r2")
        self.assertEqual((p["weights_digest"], p["bundle_digest"], p["consistent"]), ("w1", "b1", True))
        p = impl.rollback_plan(H, "r2", revert_bundle=False)
        self.assertEqual(p["bundle_digest"], "b2")
        self.assertFalse(p["consistent"])
        self.assertIsNone(impl.rollback_plan(H, "r1"))


if __name__ == "__main__":
    unittest.main()
