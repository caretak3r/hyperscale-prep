import unittest

import labkit

impl = labkit.load_impl()

GOOD = """# Design
## Scope and SLOs
120 clusters, 10,000 nodes, 16,000 GPUs.
## Architecture
Cluster per fabric for training, small clusters for inference.
## Deep dive: scheduling
## Operations and SLOs
## Security
## Tradeoffs
"""


class Todo1(unittest.TestCase):
    def test_score(self):
        r = impl.score_design(GOOD)
        self.assertEqual(r["score"], 100, r)
        bad = GOOD.replace("## Security\n", "").replace("small clusters", "one big cluster").replace("Cluster per fabric", "One cluster")
        r = impl.score_design(bad)
        self.assertIn("security", r["missing"])
        self.assertIn("clusters", r["missing"])


class Todo2(unittest.TestCase):
    def test_time(self):
        good = [{"name": "clarifying", "minutes": 5}, {"name": "architecture", "minutes": 20}, {"name": "security", "minutes": 10}, {"name": "wrap", "minutes": 20}]
        self.assertEqual(impl.time_plan(good)["flags"], [])
        bad = [{"name": "clarifying", "minutes": 20}, {"name": "architecture", "minutes": 30}, {"name": "security", "minutes": 2}]
        f = impl.time_plan(bad)["flags"]
        self.assertIn("too long clarifying", f)
        self.assertIn("security too late", f)
        self.assertIn("no security", impl.time_plan([{"name": "architecture", "minutes": 30}])["flags"])


class Todo3(unittest.TestCase):
    def test_shared(self):
        deps = {"training-job": ["hall-3", "spine-3a"], "inference-use1": ["hall-3", "spine-3b"], "inf-use1-c": ["hall-3", "spine-3b"], "other": ["hall-1"]}
        r = impl.shared_cause(["training-job", "inference-use1", "inf-use1-c"], deps, [{"target": "spine-3a", "time": "09:30"}, {"target": "hall-3", "time": "09:30"}])
        self.assertEqual(r["shared"], ["hall-3"])
        self.assertEqual(r["candidates"], ["hall-3"])
        self.assertTrue(r["explained"])


if __name__ == "__main__":
    unittest.main()
