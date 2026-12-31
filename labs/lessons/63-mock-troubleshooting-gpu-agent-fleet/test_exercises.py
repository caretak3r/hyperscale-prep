import unittest

import labkit

impl = labkit.load_impl()

PAGES = [{"id": "P1", "minute": 2, "components": ["inference", "registry"]}, {"id": "P2", "minute": 5, "components": ["sandbox", "registry"]},
         {"id": "P3", "minute": -8, "components": ["training"]}, {"id": "P4", "minute": 9, "components": ["apiserver", "registry"]}]
CHANGES = [{"id": "ca-rotation", "minute": -2, "affects": ["registry"]}, {"id": "driver-upgrade", "minute": -20, "affects": ["training"]}, {"id": "old-deploy", "minute": -300, "affects": ["inference"]}]


class Todo1(unittest.TestCase):
    def test_corr(self):
        r = impl.correlate_changes(PAGES, CHANGES)
        self.assertEqual(r["candidates"]["P1"], ["ca-rotation"])
        self.assertEqual(r["candidates"]["P3"], ["driver-upgrade"])
        self.assertEqual(r["shared"], ["ca-rotation"])
        self.assertEqual(r["unexplained"], ["P3"])


class Todo2(unittest.TestCase):
    def test_fix(self):
        self.assertTrue(impl.evaluate_fix({"action": "revert_git"})["mitigates"])
        r = impl.evaluate_fix({"action": "patch_forward", "disables": ["tls_verify"]})
        self.assertFalse(r["safe"])
        self.assertFalse(impl.evaluate_fix({"action": "restart_healthy_pods"})["mitigates"])


class Todo3(unittest.TestCase):
    def test_score(self):
        good = {"command": 3, "change": 4, "mitigation": 3, "diagnosis": 3, "safe_fix": 3, "second_cause": 3, "postmortem": 3}
        self.assertTrue(impl.score_incident(good)["pass"])
        bad = dict(good, safe_fix=2, command=4, change=4, diagnosis=4)
        r = impl.score_incident(bad)
        self.assertFalse(r["pass"])
        self.assertIn("safe fix below 3", r["reasons"])
        one = dict(good, postmortem=1)
        self.assertIn("dimension scored 1: postmortem", impl.score_incident(one)["reasons"])


if __name__ == "__main__":
    unittest.main()
