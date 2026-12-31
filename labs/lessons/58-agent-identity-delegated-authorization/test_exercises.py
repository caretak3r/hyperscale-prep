import unittest

import labkit

impl = labkit.load_impl()

ALICE = {"sub": "alice", "scopes": ["tickets:read", "tickets:write", "refunds:create", "users:delete"]}
AGENT = {"sub": "agent-7"}
REG = ["tickets:read", "tickets:write", "refunds:create"]
POL = {"read_ticket": {"scope": "tickets:read", "risky": False}, "refund": {"scope": "refunds:create", "risky": True},
       "delete_user": {"scope": "users:delete", "risky": True}}


class Todo1(unittest.TestCase):
    def test_exchange(self):
        r = impl.exchange_token(ALICE, AGENT, ["tickets:read", "users:delete", "refunds:create"], REG)
        self.assertEqual(r["scope"], ["refunds:create", "tickets:read"])
        self.assertEqual(r["act"], "agent-7")
        self.assertEqual(r["mode"], "delegation")
        self.assertFalse(impl.exchange_token(ALICE, None, ["tickets:read"], REG)["ok"])
        r = impl.exchange_token(ALICE, None, ["tickets:read"], REG, require_actor=False)
        self.assertEqual(r["mode"], "impersonation")


class Todo2(unittest.TestCase):
    def test_authz(self):
        tok = impl.exchange_token(ALICE, AGENT, ["tickets:read", "refunds:create"], REG)
        self.assertTrue(impl.authorize_action(tok, "read_ticket", POL, [])["allowed"])
        self.assertEqual(impl.authorize_action(tok, "refund", POL, [])["reason"], "step-up required")
        appr = [{"sub": "alice", "act": "agent-7", "action": "refund", "approved": True}]
        self.assertTrue(impl.authorize_action(tok, "refund", POL, appr)["allowed"])
        wrong = [{"sub": "bob", "act": "agent-7", "action": "refund", "approved": True}]
        self.assertEqual(impl.authorize_action(tok, "refund", POL, wrong)["reason"], "step-up required")
        self.assertEqual(impl.authorize_action(tok, "delete_user", POL, [])["reason"], "missing scope")
        self.assertEqual(impl.authorize_action(tok, "read_ticket", POL, [], killed_agents=["agent-7"])["reason"], "agent killed")


class Todo3(unittest.TestCase):
    def test_kill(self):
        agents = [{"id": "a", "token_age_s": 100, "cached_for_s": 30}, {"id": "b", "token_age_s": 590, "cached_for_s": 0}]
        r = impl.kill_switch(agents, 600, 60)
        self.assertEqual(r["per_agent"], {"a": 530, "b": 10})
        self.assertEqual(r["fleet_s"], 530)
        self.assertEqual(r["bound_s"], 660)
        self.assertEqual(impl.kill_switch(agents, 600, 60, revoke_push=True)["fleet_s"], 0)


if __name__ == "__main__":
    unittest.main()
