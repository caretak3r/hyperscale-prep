"""Reference solution for the Lesson 34 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def egress_decision(request, policy):
    host = request["host"]
    if host in policy.get("metadata_ips", []):
        return {"decision": "deny", "reason": "metadata"}
    if request["kind"] == "dns":
        if host in policy.get("dns_allowed_hosts", []):
            return {"decision": "allow", "reason": "allowed"}
        return {"decision": "deny", "reason": "dns"}
    if host not in policy.get("allowed_hosts", []):
        return {"decision": "deny", "reason": "not_allowed"}
    if policy.get("proxy_required") and not request.get("via_proxy"):
        return {"decision": "deny", "reason": "direct"}
    return {"decision": "allow", "reason": "allowed"}


def sandbox_findings(spec):
    f = []
    if spec.get("automount_service_account_token", True):
        f.append("service account token automounted")
    if spec.get("metadata_reachable"):
        f.append("metadata reachable")
    if spec.get("run_as_root"):
        f.append("runs as root")
    if spec.get("privileged"):
        f.append("privileged")
    if not spec.get("read_only_root_fs"):
        f.append("writable root filesystem")
    if spec.get("runtime", "runc") == "runc":
        f.append("weak runtime isolation")
    return sorted(f)


def execute_tool(calls, ledger):
    out = []
    executed = sum(1 for v in ledger.values())
    for c in calls:
        key = c.get("idempotency_key")
        if c.get("side_effect") and not key:
            out.append({"tool": c["tool"], "status": "rejected", "result": None})
            continue
        if key and key in ledger:
            out.append({"tool": c["tool"], "status": "deduplicated", "result": ledger[key]})
            continue
        executed += 1
        result = "executed:%s:%d" % (c["tool"], executed)
        if key:
            ledger[key] = result
        out.append({"tool": c["tool"], "status": "executed", "result": result})
    return out
