import unittest

import labkit

impl = labkit.load_impl()

PODS = [
    {"name": "frontend-a", "labels": {"app": "frontend", "ignore_pod-template-hash": "abc"}},
    {"name": "frontend-b", "labels": {"app": "frontend", "ignore_pod-template-hash": "def"}},
    {"name": "api", "labels": {"app": "api"}},
    {"name": "db", "labels": {"app": "db"}},
]
POLICIES = [
    {"endpoint": {"app": "api"}, "from": {"app": "frontend"}, "ports": [8080]},
    {"endpoint": {"app": "db"}, "from": {"app": "api"}, "ports": [5432]},
]


class Todo1(unittest.TestCase):
    def test_same_labels_same_identity(self):
        ids = impl.identity_for(PODS)
        self.assertEqual(ids["frontend-a"], ids["frontend-b"])
        self.assertNotEqual(ids["frontend-a"], ids["api"])
        self.assertEqual(len(set(ids.values())), 3)


class Todo2(unittest.TestCase):
    def flow(self, src, dst, port):
        return {"src_labels": {"app": src}, "dst_labels": {"app": dst}, "port": port, "proto": "tcp"}

    def test_allowed(self):
        self.assertEqual(impl.policy_verdict(self.flow("frontend", "api", 8080), POLICIES), "FORWARDED")

    def test_wrong_source(self):
        self.assertEqual(impl.policy_verdict(self.flow("frontend", "db", 5432), POLICIES), "DROPPED")

    def test_wrong_port(self):
        self.assertEqual(impl.policy_verdict(self.flow("frontend", "api", 9090), POLICIES), "DROPPED")

    def test_no_policy_allows(self):
        self.assertEqual(impl.policy_verdict(self.flow("db", "frontend", 80), POLICIES), "FORWARDED")


class Todo3(unittest.TestCase):
    def test_exhaustion(self):
        r = impl.ipam_allocate(2, [("add", "a"), ("add", "b"), ("add", "c"), ("del", "a"), ("add", "d")])
        self.assertEqual(r["failed"], ["c"])
        self.assertEqual(r["allocated"], ["b", "d"])
        self.assertEqual(r["free"], 0)

    def test_delete_unallocated(self):
        r = impl.ipam_allocate(1, [("add", "a"), ("add", "b"), ("del", "b")])
        self.assertEqual(r["allocated"], ["a"])
        self.assertEqual(r["free"], 0)


if __name__ == "__main__":
    unittest.main()
