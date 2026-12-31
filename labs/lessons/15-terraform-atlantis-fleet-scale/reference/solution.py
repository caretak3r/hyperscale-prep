"""Reference solution for the Lesson 15 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def plan_summary(plan):
    out = {"create": 0, "update": 0, "delete": 0, "replace": 0}
    for r in plan:
        a = set(r.get("actions", []))
        if "delete" in a and "create" in a:
            out["replace"] += 1
        elif "create" in a:
            out["create"] += 1
        elif "update" in a:
            out["update"] += 1
        elif "delete" in a:
            out["delete"] += 1
    return out


STORAGE = ("aws_s3_bucket", "google_storage_bucket")


def policy_violations(plan):
    out = []
    for r in plan:
        addr, after, actions = r["address"], r.get("after") or {}, set(r.get("actions", []))
        if addr.startswith("prod.") and "delete" in actions:
            out.append(addr + ": destructive prod change")
        if actions == {"delete"}:
            continue
        if r.get("type") in STORAGE:
            if after.get("acl") in ("public-read", "public-read-write") or after.get("public_access_prevention") == "inherited" \
                    or after.get("uniform_bucket_level_access") is False:
                out.append(addr + ": public bucket")
            if after.get("encryption") == "none":
                out.append(addr + ": unencrypted")
        if r.get("type") in ("aws_security_group_rule", "google_compute_firewall"):
            if "0.0.0.0/0" in (after.get("cidr_blocks") or []) and after.get("from_port") in (22, 3389):
                out.append(addr + ": open ingress")
    return sorted(out)


def apply_allowed(state):
    reasons = []
    if not state.get("approved"):
        reasons.append("not approved")
    if state.get("violations"):
        reasons.append("policy violations")
    if state.get("plan_commit") != state.get("main_commit"):
        reasons.append("stale plan")
    lb = state.get("locked_by")
    if lb is not None and lb != state.get("pr"):
        reasons.append("locked by another PR")
    return {"allowed": not reasons, "reasons": sorted(reasons)}
