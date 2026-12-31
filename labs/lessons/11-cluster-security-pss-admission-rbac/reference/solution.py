"""Reference solution for the Lesson 11 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def pss_restricted_violations(pod):
    v = []
    if pod.get("hostNetwork"):
        v.append("pod: hostNetwork")
    if pod.get("hostPID"):
        v.append("pod: hostPID")
    if pod.get("hostPath_volumes"):
        v.append("pod: hostPath")
    for c in pod.get("containers", []):
        n = c["name"]
        if c.get("privileged"):
            v.append(n + ": privileged")
        if c.get("allowPrivilegeEscalation", True):
            v.append(n + ": allowPrivilegeEscalation")
        if not c.get("runAsNonRoot", False):
            v.append(n + ": runAsNonRoot")
        if c.get("capabilities_add") or "ALL" not in [x.upper() for x in c.get("capabilities_drop", [])]:
            v.append(n + ": capabilities")
        if c.get("seccompProfile") not in ("RuntimeDefault", "Localhost"):
            v.append(n + ": seccompProfile")
        if not c.get("readOnlyRootFilesystem", False):
            v.append(n + ": readOnlyRootFilesystem")
    return sorted(v)


def rbac_risks(role):
    findings = set()
    for r in role.get("rules", []):
        groups, res, verbs = r.get("apiGroups", []), r.get("resources", []), r.get("verbs", [])
        if "*" in groups or "*" in res or "*" in verbs:
            findings.add("wildcard")
        if any(v in ("bind", "escalate", "impersonate") for v in verbs):
            findings.add("privilege escalation verb")
        reads = any(v in ("get", "list", "watch", "*") for v in verbs)
        writes = any(v in ("create", "update", "patch", "*") for v in verbs)
        if reads and ("secrets" in res or "*" in res):
            findings.add("secrets read")
        if writes and ("*" in res or any(x in res for x in ("roles", "clusterroles", "rolebindings", "clusterrolebindings"))):
            findings.add("rbac write")
    return sorted(findings)


def webhook_outcome(webhook_up, failure_policy, policy_allows):
    if webhook_up:
        return {"admitted": bool(policy_allows), "checked": True}
    return {"admitted": failure_policy == "Ignore", "checked": False}
