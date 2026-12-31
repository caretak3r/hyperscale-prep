import unittest

import labkit

impl = labkit.load_impl()

LEVELS = {
    "workload-high": {"concurrency": 20, "queue_limit": 50},
    "global-default": {"concurrency": 10, "queue_limit": 20},
    "catch-all": {"concurrency": 2, "queue_limit": 2},
}


class Todo1(unittest.TestCase):
    def test_mutating(self):
        for v in ("POST", "PUT", "PATCH", "DELETE"):
            self.assertEqual(impl.classify_request({"verb": v, "scope": "resource"}), "mutating")

    def test_lists_by_scope(self):
        self.assertEqual(impl.classify_request({"verb": "LIST", "scope": "cluster"}), "list_cluster")
        self.assertEqual(impl.classify_request({"verb": "LIST", "scope": "namespace"}), "list_namespace")

    def test_reads(self):
        self.assertEqual(impl.classify_request({"verb": "GET", "scope": "resource"}), "read")
        self.assertEqual(impl.classify_request({"verb": "WATCH", "scope": "cluster"}), "read")


class Todo2(unittest.TestCase):
    def test_executing(self):
        self.assertEqual(impl.apf_admit("workload-high", {"workload-high": {"executing": 5, "queued": 0}}, LEVELS), "executing")

    def test_queued(self):
        self.assertEqual(impl.apf_admit("catch-all", {"catch-all": {"executing": 2, "queued": 1}}, LEVELS), "queued")

    def test_rejected(self):
        self.assertEqual(impl.apf_admit("catch-all", {"catch-all": {"executing": 2, "queued": 2}}, LEVELS), "rejected")

    def test_levels_are_isolated(self):
        state = {"catch-all": {"executing": 2, "queued": 2}, "workload-high": {"executing": 3, "queued": 0}}
        self.assertEqual(impl.apf_admit("workload-high", state, LEVELS), "executing")


class Todo3(unittest.TestCase):
    def test_healthy(self):
        self.assertEqual(impl.etcd_health({"wal_fsync_p99_ms": 4, "leader_changes_1h": 0, "db_bytes": 1e9, "quota_bytes": 8e9, "has_leader": True}), [])

    def test_slow_disk_and_quota(self):
        p = impl.etcd_health({"wal_fsync_p99_ms": 25, "leader_changes_1h": 0, "db_bytes": 7e9, "quota_bytes": 8e9, "has_leader": True})
        self.assertEqual(p, ["wal_fsync_slow", "quota_high"])

    def test_leader(self):
        p = impl.etcd_health({"wal_fsync_p99_ms": 3, "leader_changes_1h": 4, "db_bytes": 1e9, "quota_bytes": 8e9, "has_leader": False})
        self.assertEqual(p, ["leader_changes", "no_leader"])


if __name__ == "__main__":
    unittest.main()
