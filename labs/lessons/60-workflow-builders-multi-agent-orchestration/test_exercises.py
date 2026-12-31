import unittest

import labkit

impl = labkit.load_impl()


def workload():
    arr = []
    for i in range(40):
        arr.append({"id": "burst-%d" % i, "tenant": "noisy", "arrival": 0, "duration": 5})
    for t in range(4):
        for i in range(3):
            arr.append({"id": "q%d-%d" % (t, i), "tenant": "quiet-%d" % t, "arrival": 1 + i, "duration": 5})
    return sorted(arr, key=lambda a: a["arrival"])


class Todo1(unittest.TestCase):
    def test_queue(self):
        fifo = impl.simulate_queue(workload(), 4, "fifo")
        fair = impl.simulate_queue(workload(), 4, "fair")
        self.assertGreater(fifo["quiet_p99"], fair["quiet_p99"])
        self.assertEqual(len(fifo["waits"]), 52)


class Todo2(unittest.TestCase):
    def test_agents(self):
        r = impl.run_agents({"a": ["b"], "b": ["c"], "c": []}, "a", 50, 5)
        self.assertEqual(r["steps"], 3)
        self.assertIsNone(r["stopped"])
        r = impl.run_agents({"a": ["b"], "b": ["a"]}, "a", 50, 5)
        self.assertTrue(r["loop"])
        self.assertEqual(r["stopped"], "step budget")
        self.assertEqual(r["steps"], 50)
        r = impl.run_agents({"a": ["b"] * 10, "b": []}, "a", 50, 5)
        self.assertEqual(r["stopped"], "fan-out limit")


class Todo3(unittest.TestCase):
    def test_isolation(self):
        wf = [{"id": "w1", "code_nodes": 2, "code_runner": "sandboxed", "webhook": True, "webhook_auth": True},
              {"id": "w2", "code_nodes": 2, "code_runner": "in-process", "webhook": True, "webhook_auth": False, "secrets_in_definition": True}]
        r = impl.isolation_check(wf)
        self.assertNotIn("w1", r["findings"])
        self.assertEqual(r["findings"]["w2"], ["code node in builder process", "secrets in workflow definition", "webhook without auth"])
        self.assertAlmostEqual(r["isolated_fraction"], 0.5)


if __name__ == "__main__":
    unittest.main()
