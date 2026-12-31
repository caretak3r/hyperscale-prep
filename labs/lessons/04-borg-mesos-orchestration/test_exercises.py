import copy
import unittest

import labkit

impl = labkit.load_impl()


def nodes():
    return [
        {"name": "node-a", "cpu": 8, "pods": [{"name": "be-1", "cpu": 4, "band": "best-effort"}, {"name": "batch-1", "cpu": 4, "band": "batch"}]},
        {"name": "node-b", "cpu": 8, "pods": [{"name": "prod-1", "cpu": 6, "band": "prod"}]},
        {"name": "node-c", "cpu": 8, "pods": [{"name": "be-2", "cpu": 2, "band": "best-effort"}]},
    ]


class Todo1(unittest.TestCase):
    def test_fits_most_free(self):
        ns = nodes()
        r = impl.schedule({"name": "p", "cpu": 2, "band": "batch"}, ns)
        self.assertEqual(r["node"], "node-c")
        self.assertEqual(r["victims"], [])

    def test_prod_preempts_best_effort(self):
        ns = nodes()
        for n in ns:
            n["pods"] = [p for p in n["pods"]]
        ns[2]["pods"] = [{"name": "be-2", "cpu": 8, "band": "best-effort"}]
        ns[0]["pods"] = [{"name": "prod-2", "cpu": 8, "band": "prod"}]
        ns[1]["pods"] = [{"name": "prod-1", "cpu": 8, "band": "prod"}]
        r = impl.schedule({"name": "p", "cpu": 4, "band": "prod"}, ns)
        self.assertEqual(r["node"], "node-c")
        self.assertEqual(r["victims"], ["be-2"])

    def test_best_effort_never_preempts(self):
        ns = [{"name": "node-a", "cpu": 4, "pods": [{"name": "be-1", "cpu": 4, "band": "best-effort"}]}]
        r = impl.schedule({"name": "p", "cpu": 2, "band": "best-effort"}, ns)
        self.assertTrue(r["pending"])

    def test_batch_cannot_preempt_prod(self):
        ns = [{"name": "node-a", "cpu": 4, "pods": [{"name": "prod-1", "cpu": 4, "band": "prod"}]}]
        r = impl.schedule({"name": "p", "cpu": 2, "band": "batch"}, ns)
        self.assertTrue(r["pending"])
        self.assertEqual(ns[0]["pods"][0]["name"], "prod-1")


class Todo2(unittest.TestCase):
    def test_gang_fits(self):
        ns = [{"name": "n1", "cpu": 8, "pods": []}, {"name": "n2", "cpu": 8, "pods": []}]
        r = impl.gang_schedule({"name": "train", "workers": 4, "cpu_each": 4}, ns)
        self.assertTrue(r["placed"])
        self.assertEqual(len(r["assignments"]), 4)
        self.assertEqual(sum(len(n["pods"]) for n in ns), 4)

    def test_gang_does_not_partially_place(self):
        ns = [{"name": "n1", "cpu": 8, "pods": []}, {"name": "n2", "cpu": 8, "pods": [{"name": "x", "cpu": 6, "band": "prod"}]}]
        before = copy.deepcopy(ns)
        r = impl.gang_schedule({"name": "train", "workers": 3, "cpu_each": 4}, ns)
        self.assertFalse(r["placed"])
        self.assertEqual(ns, before)


class Todo3(unittest.TestCase):
    def test_queues(self):
        self.assertEqual(impl.pending_queue({"gated": True}), "gated")
        self.assertEqual(impl.pending_queue({"seconds_since_failure": 3}), "backoff")
        self.assertEqual(impl.pending_queue({"fits_somewhere": False}), "unschedulable")
        self.assertEqual(impl.pending_queue({}), "active")


if __name__ == "__main__":
    unittest.main()
