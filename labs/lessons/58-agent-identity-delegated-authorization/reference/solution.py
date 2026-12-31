"""Reference solution for the Lesson 58 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def exchange_token(subject_token, actor_token, requested_scopes, agent_scopes, require_actor=True):
    if require_actor and not actor_token:
        return {"ok": False, "reason": "actor required"}
    scope = sorted(set(subject_token.get("scopes", [])) & set(requested_scopes) & set(agent_scopes))
    return {"ok": True, "sub": subject_token.get("sub"), "act": actor_token.get("sub") if actor_token else None,
            "scope": scope, "mode": "delegation" if actor_token else "impersonation"}


def authorize_action(token, action, policies, approvals, killed_agents=()):
    if not token.get("ok"):
        return {"allowed": False, "reason": "invalid token"}
    if token.get("act") in killed_agents:
        return {"allowed": False, "reason": "agent killed"}
    if action not in policies:
        return {"allowed": False, "reason": "unknown action"}
    p = policies[action]
    if p["scope"] not in token.get("scope", []):
        return {"allowed": False, "reason": "missing scope"}
    if p.get("risky"):
        ok = any(a.get("sub") == token.get("sub") and a.get("act") == token.get("act") and a.get("action") == action and a.get("approved") for a in approvals)
        if not ok:
            return {"allowed": False, "reason": "step-up required"}
    return {"allowed": True, "reason": "allowed"}


def kill_switch(agents, token_ttl_s, cache_ttl_s, revoke_push=False):
    per = {}
    for a in agents:
        if revoke_push:
            per[a["id"]] = 0
        else:
            per[a["id"]] = max(0, token_ttl_s - a.get("token_age_s", 0)) + a.get("cached_for_s", 0)
    return {"per_agent": per, "fleet_s": max(per.values()) if per else 0, "bound_s": token_ttl_s + cache_ttl_s}
