import unittest

import labkit

impl = labkit.load_impl()

PLAN = [
    {"address": "aws_instance.a", "type": "aws_instance", "actions": ["create"], "after": {}},
    {"address": "aws_instance.b", "type": "aws_instance", "actions": ["update"], "after": {}},
    {"address": "aws_instance.c", "type": "aws_instance", "actions": ["delete", "create"], "after": {}},
    {"address": "aws_instance.d", "type": "aws_instance", "actions": ["delete"], "after": None},
    {"address": "aws_instance.e", "type": "aws_instance", "actions": ["no-op"], "after": {}},
]


class Todo1(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(impl.plan_summary(PLAN), {"create": 1, "update": 1, "delete": 1, "replace": 1})


class Todo2(unittest.TestCase):
    def test_public_and_open(self):
        plan = [
            {"address": "aws_s3_bucket.weights", "type": "aws_s3_bucket", "actions": ["update"], "after": {"acl": "public-read"}},
            {"address": "aws_security_group_rule.ssh", "type": "aws_security_group_rule", "actions": ["create"], "after": {"cidr_blocks": ["0.0.0.0/0"], "from_port": 22}},
            {"address": "prod.google_storage_bucket.ckpt", "type": "google_storage_bucket", "actions": ["delete"], "after": None},
            {"address": "aws_s3_bucket.ok", "type": "aws_s3_bucket", "actions": ["create"], "after": {"acl": "private"}},
        ]
        v = impl.policy_violations(plan)
        self.assertIn("aws_s3_bucket.weights: public bucket", v)
        self.assertIn("aws_security_group_rule.ssh: open ingress", v)
        self.assertIn("prod.google_storage_bucket.ckpt: destructive prod change", v)
        self.assertFalse(any(x.startswith("aws_s3_bucket.ok") for x in v))


class Todo3(unittest.TestCase):
    def test_ok(self):
        r = impl.apply_allowed({"approved": True, "violations": [], "plan_commit": "a", "main_commit": "a", "locked_by": 7, "pr": 7})
        self.assertTrue(r["allowed"])

    def test_all_reasons(self):
        r = impl.apply_allowed({"approved": False, "violations": ["x"], "plan_commit": "a", "main_commit": "b", "locked_by": 8, "pr": 7})
        self.assertFalse(r["allowed"])
        self.assertEqual(r["reasons"], ["locked by another PR", "not approved", "policy violations", "stale plan"])


if __name__ == "__main__":
    unittest.main()
