"""Reference solution for the Lesson 14 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def admit_workload(workload):
    reasons = []
    if not workload.get("image_signed"):
        reasons.append("unsigned image")
    ref = workload.get("model_ref") or ""
    if "@sha256:" not in ref:
        reasons.append("model not pinned")
    if not workload.get("model_signed"):
        reasons.append("unsigned model")
    if workload.get("privileged"):
        reasons.append("privileged")
    if workload.get("host_path"):
        reasons.append("hostPath")
    if not workload.get("run_as_non_root"):
        reasons.append("not runAsNonRoot")
    return sorted(reasons)


def pool_ok(pod, node):
    want = pod["workload"]
    if node.get("labels", {}).get("pool") != want:
        return False
    if pod.get("node_selector", {}).get("pool") != want:
        return False
    tol = set(pod.get("tolerations", []))
    for t in node.get("taints", []):
        if t.endswith(":NoSchedule") and t not in tol:
            return False
    return True


def egress_allowed(destination, rules):
    for r in rules:
        h = r["host"]
        if h.startswith("*."):
            match = destination.endswith(h[1:])
        else:
            match = destination == h
        if match:
            return "ALLOW" if r["action"] == "allow" else "DENY"
    return "DENY"
