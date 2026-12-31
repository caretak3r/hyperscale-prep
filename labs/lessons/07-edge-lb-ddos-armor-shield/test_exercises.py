import unittest

import labkit

impl = labkit.load_impl()

RULES = [
    {"name": "sqli-union", "field": "query", "contains": "union select", "mode": "block"},
    {"name": "scanner-ua", "field": "header:user-agent", "contains": "sqlmap", "mode": "count"},
    {"name": "admin-path", "field": "path", "contains": "/admin", "mode": "block"},
]


class Todo1(unittest.TestCase):
    def test_clean(self):
        r = impl.evaluate_rules({"path": "/v1/chat", "query": "q=hello", "headers": {"User-Agent": "curl/8"}}, RULES)
        self.assertEqual(r, {"action": "allow", "matched": []})

    def test_block(self):
        r = impl.evaluate_rules({"path": "/search", "query": "q=1 UNION SELECT pw", "headers": {}}, RULES)
        self.assertEqual(r["action"], "block")
        self.assertEqual(r["matched"], ["sqli-union"])

    def test_count_mode_does_not_block(self):
        r = impl.evaluate_rules({"path": "/", "query": "", "headers": {"user-agent": "sqlmap/1.7"}}, RULES)
        self.assertEqual(r["action"], "allow")
        self.assertEqual(r["matched"], ["scanner-ua"])


class Todo2(unittest.TestCase):
    def test_burst_then_limit(self):
        st = {}
        allowed = [impl.rate_limit(st, "a", 0.0, 1.0, 3) for _ in range(5)]
        self.assertEqual(allowed, [True, True, True, False, False])

    def test_refill(self):
        st = {}
        for _ in range(3):
            impl.rate_limit(st, "a", 0.0, 1.0, 3)
        self.assertFalse(impl.rate_limit(st, "a", 0.5, 1.0, 3))
        self.assertTrue(impl.rate_limit(st, "a", 2.0, 1.0, 3))

    def test_clients_are_separate(self):
        st = {}
        for _ in range(3):
            impl.rate_limit(st, "a", 0.0, 1.0, 3)
        self.assertTrue(impl.rate_limit(st, "b", 0.0, 1.0, 3))


class Todo3(unittest.TestCase):
    def test_unlocked(self):
        self.assertTrue(impl.origin_allows({}, "s3cret", False))

    def test_locked(self):
        self.assertTrue(impl.origin_allows({"X-Edge-Token": "s3cret"}, "s3cret", True))
        self.assertFalse(impl.origin_allows({"X-Edge-Token": "wrong"}, "s3cret", True))
        self.assertFalse(impl.origin_allows({}, "s3cret", True))


if __name__ == "__main__":
    unittest.main()
