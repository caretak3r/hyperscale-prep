import unittest

import labkit

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_skew(self):
        r = impl.skew_check("1.32.1", ["1.32.0", "1.30.4", "1.28.9", "1.33.0"])
        self.assertEqual(r["1.32.0"], "ok")
        self.assertEqual(r["1.30.4"], "ok")
        self.assertEqual(r["1.28.9"], "too_old")
        self.assertEqual(r["1.33.0"], "newer_than_apiserver")


class Todo2(unittest.TestCase):
    def test_apis(self):
        m = [{"name": "pdb-old", "api_version": "policy/v1beta1", "removed_in_minor": 25},
             {"name": "future", "api_version": "x/v1beta1", "removed_in_minor": 40},
             {"name": "deploy", "api_version": "apps/v1", "removed_in_minor": None}]
        r = impl.deprecated_apis(m, 32)
        self.assertEqual(r["blocked"], ["pdb-old"])
        self.assertEqual(r["warning"], ["future"])
        self.assertEqual(r["ok"], 1)


class Todo3(unittest.TestCase):
    def test_drains(self):
        nodes = [{"name": "a", "pdb_allowed_disruptions": 0},
                 {"name": "b", "pdb_allowed_disruptions": 1, "gang": "pretrain", "gang_size": 256, "job_minutes_since_checkpoint": 25},
                 {"name": "c", "pdb_allowed_disruptions": 1, "gang": "small", "gang_size": 8, "job_minutes_since_checkpoint": 25},
                 {"name": "d", "pdb_allowed_disruptions": 1, "gang": None}]
        self.assertEqual([x["action"] for x in impl.drain_plan(nodes, 30)],
                         ["blocked_by_pdb", "checkpoint_and_yield_gang", "drain_with_gang_restart", "drain"])


if __name__ == "__main__":
    unittest.main()
