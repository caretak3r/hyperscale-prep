import copy
import unittest

import labkit
from scenarios import BUNDLE, LIMITS, action, approval, checkpoint, control, evidence

impl = labkit.load_impl()


class Todo1(unittest.TestCase):
    def test_bounds(self):
        self.assertAlmostEqual(impl.error_upper(0, 20), 0.161130, places=5)
        self.assertAlmostEqual(impl.error_upper(0, 300), 0.01264, places=4)
        self.assertAlmostEqual(impl.error_upper(5, 100), 0.11175, places=4)

    def test_edges(self):
        self.assertEqual(impl.error_upper(0, 0), 1.0)
        self.assertEqual(impl.error_upper(3, 3), 1.0)
        for errors, cases in ((-1, 3), (4, 3), (0, -1), (1.5, 3)):
            with self.assertRaises(ValueError):
                impl.error_upper(errors, cases)


class Todo2(unittest.TestCase):
    def test_promote(self):
        self.assertEqual(impl.graduate(evidence(300, 1), BUNDLE), "auto")
        self.assertEqual(impl.graduate(evidence(299), BUNDLE), "approval")
        self.assertEqual(impl.graduate(evidence(300, 2), BUNDLE), "approval")

    def test_restrictions(self):
        for changes in ({"bundle": "other"}, {"risk": "irreversible"},
                        {"risk": "unknown"}, {"critical": 1}):
            self.assertEqual(impl.graduate(evidence(1000, **changes), BUNDLE), "approval")


class Todo3(unittest.TestCase):
    def chain(self):
        c = []
        impl.append_audit(c, {"type": "intent", "id": 1})
        impl.append_audit(c, {"type": "result", "id": 1})
        return c

    def test_chain(self):
        import hashlib
        c = []
        event = {"nested": [1]}
        h = impl.append_audit(c, event)
        event["nested"].append(2)
        self.assertEqual(c[0]["event"], {"nested": [1]})
        self.assertEqual(c[0]["prev"], "0" * 64)
        body = {"seq": 0, "prev": "0" * 64, "event": {"nested": [1]}}
        self.assertEqual(h, hashlib.sha256(impl.canonical(body)).hexdigest())
        self.assertTrue(impl.verify_audit([], {"length": 0, "hash": "0" * 64}))
        c = self.chain()
        self.assertTrue(impl.verify_audit(c, checkpoint(c)))

    def test_tamper(self):
        c = self.chain()
        cp = checkpoint(c)
        bad = copy.deepcopy(c)
        bad[0]["event"]["id"] = 2
        self.assertFalse(impl.verify_audit(bad, cp))
        self.assertFalse(impl.verify_audit(c[:-1], cp))
        self.assertFalse(impl.verify_audit(list(reversed(c)), cp))
        rewritten = []
        impl.append_audit(rewritten, {"type": "intent", "id": 2})
        self.assertFalse(impl.verify_audit(rewritten, cp))
        extra = copy.deepcopy(c)
        extra[0]["extra"] = True
        self.assertFalse(impl.verify_audit(extra, cp))


class Todo4(unittest.TestCase):
    def test_precedence(self):
        a = action()
        self.assertEqual(impl.decide(a, "tenant-a", control(), 100, "auto"), "execute")
        self.assertEqual(impl.decide(a, "tenant-b", control(), 100, "auto"), "deny:tenant")
        self.assertEqual(impl.decide(a, "", control(), 100, "auto"), "deny:tenant")
        kills = [("tool", "close_case"), ("tenant", "tenant-a"), ("global", "*")]
        self.assertEqual(impl.decide(a, "tenant-a", control(kills), 100, "auto"), "deny:kill-global")
        self.assertEqual(impl.decide(a, "tenant-a", control(kills[:2]), 100, "auto"), "deny:kill-tenant")
        self.assertEqual(impl.decide(a, "tenant-a", control(kills[:1]), 100, "auto"), "deny:kill-tool")
        self.assertEqual(impl.decide(a, "tenant-a", control([("tenant", "tenant-b")]), 100, "auto"),
                         "execute")

    def test_freshness(self):
        a = action()
        self.assertEqual(impl.decide(a, "tenant-a", None, 100, "auto"), "deny:stale-control")
        self.assertEqual(impl.decide(a, "tenant-a", control(), 100.5, "auto"), "execute")
        self.assertEqual(impl.decide(a, "tenant-a", control(), 100.6, "auto"), "deny:stale-control")
        self.assertEqual(impl.decide(a, "tenant-a", control(), 99, "auto"), "deny:stale-control")

    def test_approval(self):
        a = action()
        self.assertEqual(impl.decide(a, "tenant-a", control(), 100, "approval"), "pending:approval")
        self.assertEqual(impl.decide(a, "tenant-a", control(), 100, "approval", approval(impl, a)),
                         "execute")
        for ok in (approval(impl, action(resource="case-2")),
                   approval(impl, a, approver="mallory"),
                   approval(impl, a, expires_at=100)):
            self.assertEqual(impl.decide(a, "tenant-a", control(), 100, "approval", ok),
                             "deny:approval")
        self.assertEqual(impl.decide(a, "tenant-a", control(), 100, "unknown"), "deny:mode")
        self.assertEqual(impl.decide(a, "tenant-a", control([("global", "*")]), 100,
                                     "approval", approval(impl, a)), "deny:kill-global")


class Todo5(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(impl.breaker([], LIMITS), "closed")
        h = [{"action": str(i), "tokens": 1} for i in range(10)]
        self.assertEqual(impl.breaker(h, LIMITS), "open:steps")
        self.assertEqual(impl.breaker([{"action": "a", "tokens": 4000}], LIMITS), "open:tokens")

    def test_loop(self):
        h = [{"action": "a", "tokens": 1}, {"action": "b", "tokens": 1},
             {"action": "a", "tokens": 1}]
        self.assertEqual(impl.breaker(h, LIMITS), "closed")
        loop = [{"action": "a", "tokens": 1}] * 3
        self.assertEqual(impl.breaker(loop, LIMITS), "open:loop")
