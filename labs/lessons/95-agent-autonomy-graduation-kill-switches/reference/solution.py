"""Reference solution for the Lesson 95 lab."""
import copy
import hashlib
import json
import math


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def error_upper(errors, cases):
    """TODO 1: Estimate an upper bound on the action error rate.

    Raise ValueError unless errors and cases are integers (use isinstance), errors >= 0,
    cases >= 0 and errors <= cases. Return 1.0 if cases == 0, or if errors == cases.
    Otherwise compute the upper end of the Wilson score interval with z = 1.96:
      p = errors / cases
      center = p + z*z / (2*cases)
      margin = z * sqrt(p*(1-p)/cases + z*z / (4*cases*cases))
      upper = (center + margin) / (1 + z*z/cases)
    Return min(1.0, upper)."""
    if (not isinstance(errors, int) or not isinstance(cases, int)
            or errors < 0 or cases < 0 or errors > cases):
        raise ValueError("invalid error or case count")
    if cases == 0:
        return 1.0
    z = 1.96
    p = errors / cases
    denominator = 1 + z * z / cases
    center = p + z * z / (2 * cases)
    margin = z * math.sqrt(p * (1 - p) / cases + z * z / (4 * cases * cases))
    if errors == cases:
        return 1.0
    return min(1.0, (center + margin) / denominator)


def graduate(evidence, current_bundle):
    """TODO 2: Decide whether an action class can move to auto-execution.

    Compute error_upper(evidence["errors"], evidence["cases"]) first.
    Return "approval" if any of these holds:
    - evidence["bundle"] differs from current_bundle;
    - evidence["risk"] is not "reversible";
    - evidence["critical"] != 0;
    - evidence["cases"] < 300 or the upper bound > 0.02.
    Otherwise return "auto". Thresholds are illustrative."""
    upper = error_upper(evidence["errors"], evidence["cases"])
    if evidence["bundle"] != current_bundle:
        return "approval"
    if evidence["risk"] != "reversible":
        return "approval"
    if evidence["critical"] != 0:
        return "approval"
    if evidence["cases"] < 300 or upper > 0.02:
        return "approval"
    return "auto"


def append_audit(chain, event):
    """TODO 3: Append an event to a hash chain and return the new hash.

    Build an entry with seq = len(chain), prev = the last entry's hash (or "0" * 64
    for an empty chain), and event = a deep copy of event. Set entry["hash"] to
    the SHA-256 hex digest of canonical(entry), before adding the hash itself.
    Append the entry to chain and return its hash."""
    entry = {
        "seq": len(chain),
        "prev": chain[-1]["hash"] if chain else "0" * 64,
        "event": copy.deepcopy(event),
    }
    entry["hash"] = hashlib.sha256(canonical(entry)).hexdigest()
    chain.append(entry)
    return entry["hash"]


def verify_audit(chain, checkpoint):
    """TODO 3: Verify a hash chain against an independently stored checkpoint.

    Return False if any entry's keys are not exactly seq, prev, event and hash.
    For each entry at index i, require seq == i, prev == the previous hash (starting
    from "0" * 64), and a matching SHA-256 of the canonical seq, prev and event body.
    Finally return True only if checkpoint equals {"length": len(chain),
    "hash": final hash or "0" * 64}."""
    prev = "0" * 64
    for i, entry in enumerate(chain):
        if set(entry) != {"seq", "prev", "event", "hash"}:
            return False
        body = {"seq": entry["seq"], "prev": entry["prev"], "event": entry["event"]}
        if entry["seq"] != i or entry["prev"] != prev:
            return False
        if hashlib.sha256(canonical(body)).hexdigest() != entry["hash"]:
            return False
        prev = entry["hash"]
    return checkpoint == {"length": len(chain), "hash": prev}


def decide(action, authenticated_tenant, control, now, mode, approval=None):
    """TODO 4: Authorize one action immediately before dispatch.

    Check in this order:
    - Deny "deny:tenant" if authenticated_tenant is empty or differs from action["tenant"].
    - Deny "deny:stale-control" if control is None or now - control["refreshed_at"]
      is negative or greater than 0.5 seconds.
    - For (scope, value) in ("global", "*"), ("tenant", authenticated_tenant),
      ("tool", action["tool"]), deny "deny:kill-<scope>" if any control["kills"]
      entry has that scope and value.
    - If mode == "auto", return "execute". If mode is neither "auto" nor "approval",
      return "deny:mode".
    - If approval is None, return "pending:approval".
    - Deny "deny:approval" unless approval["action_digest"] equals the SHA-256 hex
      digest of canonical(action), approval["approver"] is in
      approval["authorized_approvers"], and now < approval["expires_at"].
    Otherwise return "execute".

    In production the trusted service supplies the authorized approver list;
    never accept that list from the agent."""
    if not authenticated_tenant or action["tenant"] != authenticated_tenant:
        return "deny:tenant"
    if control is None:
        return "deny:stale-control"
    age = now - control["refreshed_at"]
    if age < 0 or age > 0.5:
        return "deny:stale-control"
    for scope, value in (("global", "*"), ("tenant", authenticated_tenant),
                         ("tool", action["tool"])):
        for kill in control["kills"]:
            if kill["scope"] == scope and kill["value"] == value:
                return "deny:kill-" + scope
    if mode == "auto":
        return "execute"
    if mode != "approval":
        return "deny:mode"
    if approval is None:
        return "pending:approval"
    digest = hashlib.sha256(canonical(action)).hexdigest()
    if (approval["action_digest"] != digest
            or approval["approver"] not in approval["authorized_approvers"]
            or now >= approval["expires_at"]):
        return "deny:approval"
    return "execute"


def breaker(history, limits):
    """TODO 5: Check a run's history before admitting another step.

    Check in order and return:
    - "open:steps" if len(history) >= limits["max_steps"];
    - "open:tokens" if the sum of history tokens >= limits["max_tokens"];
    - "open:loop" if history has at least limits["repeats"] entries and the last
      limits["repeats"] entries all have the same action;
    - otherwise "closed".
    limits["repeats"] is a positive integer."""
    if len(history) >= limits["max_steps"]:
        return "open:steps"
    if sum(h["tokens"] for h in history) >= limits["max_tokens"]:
        return "open:tokens"
    repeat = limits["repeats"]
    if len(history) >= repeat:
        tail = [h["action"] for h in history[-repeat:]]
        if all(a == tail[0] for a in tail):
            return "open:loop"
    return "closed"
