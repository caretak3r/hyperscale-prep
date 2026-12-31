"""Reference solution for the Lesson 52 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def validate_token(token, gateway_resource, now):
    if str(token.get("alg", "")).lower() == "none":
        return {"ok": False, "reason": "alg none"}
    if now >= token.get("exp", 0):
        return {"ok": False, "reason": "expired"}
    aud = token.get("aud", [])
    if isinstance(aud, str):
        aud = [aud]
    if gateway_resource not in aud:
        return {"ok": False, "reason": "audience mismatch"}
    return {"ok": True, "reason": "ok"}


def _tool_hash(d):
    import hashlib
    import json
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def pin_tools(pinned, current):
    unchanged = sorted(t for t in pinned if t in current and _tool_hash(pinned[t]) == _tool_hash(current[t]))
    changed = sorted(t for t in pinned if t in current and _tool_hash(pinned[t]) != _tool_hash(current[t]))
    new = sorted(t for t in current if t not in pinned)
    removed = sorted(t for t in pinned if t not in current)
    return {"unchanged": unchanged, "changed": changed, "new": new, "removed": removed, "blocked": list(changed)}


def retry_decision(call, attempts, max_attempts=3):
    if attempts >= max_attempts:
        return {"action": "give_up", "reason": "attempt limit"}
    outcome = call.get("outcome")
    if outcome == "not_sent":
        return {"action": "retry", "reason": "request never reached the server"}
    if outcome == "error_response":
        if call.get("retryable", False):
            return {"action": "retry", "reason": "server reported a retryable error"}
        return {"action": "fail", "reason": "server reported a permanent error"}
    if call.get("idempotent") or call.get("idempotency_key"):
        return {"action": "retry", "reason": "safe to repeat"}
    if not call.get("reconciled", False):
        return {"action": "reconcile", "reason": "check whether the side effect happened"}
    return {"action": "give_up", "reason": "non-idempotent call may have executed"}
