import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_grouping(self):
        alerts = [{"name": "CellDown", "cell": "a", "level": "cell"}, {"name": "NodeNotReady-1", "cell": "a", "level": "node"},
                  {"name": "PodCrash-2", "cell": "a", "level": "pod"}, {"name": "PodCrash-9", "cell": "b", "level": "pod"}]
        g = impl.group_alerts(alerts)
        self.assertEqual(g["a"]["notify"], ["CellDown"])
        self.assertEqual(g["a"]["inhibited"], ["NodeNotReady-1", "PodCrash-2"])
        self.assertEqual(g["b"]["notify"], ["PodCrash-9"])


class Todo2(unittest.TestCase):
    def test_budget(self):
        r = impl.remediation_budget(100, 0, ["n%d" % i for i in range(35)], 0.1)
        self.assertEqual(len(r["cordon"]), 10)
        self.assertEqual(len(r["skipped"]), 25)
        self.assertTrue(r["frozen"])
        r = impl.remediation_budget(100, 8, ["x", "y", "z"], 0.1)
        self.assertEqual(r["cordon"], ["x", "y"])


class Todo3(unittest.TestCase):
    def test_timing(self):
        t = impl.incident_timing({"breach": 0, "page": 3, "ack": 8, "mitigated": 30})
        self.assertEqual(t, {"detect": 3, "ack": 5, "mitigate": 22, "total": 30})


if __name__ == "__main__":
    unittest.main()
