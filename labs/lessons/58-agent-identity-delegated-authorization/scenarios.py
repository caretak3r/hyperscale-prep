"""Scenarios for the Lesson 58 lab: delegation, step-up and kill switches."""
import labkit

ADMIN = {"sub": "alice-admin", "scopes": ["tickets:read", "tickets:write", "refunds:create", "users:delete"]}
USER = {"sub": "bob", "scopes": ["tickets:read", "tickets:write"]}
AGENT = {"sub": "support-agent"}
REG = ["tickets:read", "tickets:write", "refunds:create"]
POL = {"read_ticket": {"scope": "tickets:read", "risky": False},
       "refund": {"scope": "refunds:create", "risky": True},
       "delete_user": {"scope": "users:delete", "risky": True}}


def baseline(impl):
    """Delegated token for a support agent."""
    labkit.heading("Baseline: bob delegates to support-agent")
    t = impl.exchange_token(USER, AGENT, ["tickets:read", "tickets:write"], REG)
    print("sub=%s act=%s mode=%s scope=%s" % (t["sub"], t["act"], t["mode"], ", ".join(t["scope"])))
    r = impl.authorize_action(t, "read_ticket", POL, [])
    print("read_ticket: allowed=%s reason=%s" % (r["allowed"], r["reason"]))


def drill(impl):
    """Break it: impersonation, scope union, missing approval, kill switch."""
    labkit.heading("Drill A: token exchange modes")
    rows = []
    for label, actor, req in [("actor required, no actor token", None, True), ("impersonation allowed", None, False), ("delegation", AGENT, True)]:
        t = impl.exchange_token(USER, actor, ["tickets:read"], REG, require_actor=req)
        if t["ok"]:
            rows.append([label, "issued", t["sub"], t["act"] or "-", t["mode"], ", ".join(t["scope"])])
        else:
            rows.append([label, "rejected: " + t["reason"], "-", "-", "-", "-"])
    labkit.table(rows, ["case", "result", "sub", "act", "mode", "scope"])
    print("Without act, audit logs show bob doing what the agent did.")

    labkit.heading("Drill B: admin delegates to support-agent; requested scopes")
    req = ["tickets:read", "refunds:create", "users:delete"]
    t = impl.exchange_token(ADMIN, AGENT, req, REG)
    union = sorted(set(ADMIN["scopes"]) | set(REG))
    print("requested: %s" % ", ".join(req))
    print("intersection (correct): %s" % ", ".join(t["scope"]))
    print("union (wrong): %s" % ", ".join(union))

    labkit.heading("Drill C: actions with step-up and kill switch")
    approvals = [{"sub": "alice-admin", "act": "support-agent", "action": "refund", "approved": True}]
    rows = []
    cases = [("read_ticket", t, [], ()), ("refund, no approval", t, [], ()), ("refund, approved", t, approvals, ()),
             ("delete_user", t, approvals, ()), ("read_ticket, agent killed", t, [], ("support-agent",))]
    for label, tok, appr, killed in cases:
        r = impl.authorize_action(tok, label.split(",")[0], POL, appr, killed_agents=killed)
        rows.append([label, "allow" if r["allowed"] else "deny", r["reason"]])
    labkit.table(rows, ["action", "decision", "reason"])

    labkit.heading("Drill D: kill-switch propagation, token TTL 600 s, cache TTL 60 s")
    agents = [{"id": "agent-a", "token_age_s": 10, "cached_for_s": 50}, {"id": "agent-b", "token_age_s": 300, "cached_for_s": 20},
              {"id": "agent-c", "token_age_s": 595, "cached_for_s": 0}]
    rows = []
    for push in (False, True):
        k = impl.kill_switch(agents, 600, 60, revoke_push=push)
        rows.append(["revocation push" if push else "expiry only"] + ["%d s" % k["per_agent"][a["id"]] for a in agents] + ["%d s" % k["fleet_s"], "%d s" % k["bound_s"]])
    labkit.table(rows, ["mode", "agent-a", "agent-b", "agent-c", "fleet stopped after", "worst-case bound"])


def security(impl):
    """Hardening: agent identity."""
    labkit.heading("Security: delegated authorization")
    rows = [("agent identity", "per-agent workload identity", "ok"),
            ("agent identity", "shared service account for all agents", "REVIEW"),
            ("delegation", "actor token required", "ok"),
            ("scopes", "intersection of user, request and agent registry", "ok"),
            ("tokens", "short TTL, audience bound to the tool", "ok"),
            ("kill switch", "drilled, propagation measured", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: identity SLIs."""
    labkit.heading("SRE: SLIs from the lesson")
    print("token exchange: 49,800 of 50,000 succeeded (%s), p99 85 ms" % labkit.pct(0.996))
    print("step-up approval latency p50 40 s, p95 180 s (human in the loop)")
    print("kill-switch propagation measured in drill: 640 s with expiry only, under 5 s with revocation push")
    print("credential scope violations: 120 denied of 200,000 calls (%s)" % labkit.pct(120 / 200000))
    print("Example SLOs: 99.9% exchange success; kill switch effective within token TTL plus cache TTL, faster with push.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
