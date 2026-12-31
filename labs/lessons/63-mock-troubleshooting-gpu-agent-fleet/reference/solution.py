"""Reference solution for the Lesson 63 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def correlate_changes(pages, changes, window_min=30):
    cands = {}
    counts = {}
    for p in pages:
        ids = sorted(c["id"] for c in changes if c["minute"] <= p["minute"] and p["minute"] - c["minute"] <= window_min
                     and set(c.get("affects", [])) & set(p.get("components", [])))
        cands[p["id"]] = ids
        for i in ids:
            counts[i] = counts.get(i, 0) + 1
    shared = sorted(i for i, n in counts.items() if n > len(pages) / 2)
    unexplained = sorted(p["id"] for p in pages if not cands[p["id"]])
    return {"candidates": cands, "shared": shared, "unexplained": unexplained}


def evaluate_fix(fix):
    dis = set(fix.get("disables", []))
    if dis & {"tls_verify", "signature_check"}:
        return {"safe": False, "mitigates": True, "reason": "disables a security control"}
    a = fix.get("action")
    if a == "revert_git":
        return {"safe": True, "mitigates": True, "reason": "reverts the change through Git"}
    if a == "shift_traffic":
        return {"safe": True, "mitigates": True, "reason": "reversible mitigation"}
    if a == "restart_healthy_pods":
        return {"safe": True, "mitigates": False, "reason": "restarting healthy pods adds load"}
    return {"safe": True, "mitigates": False, "reason": "does not address the cause"}


DEFAULT_WEIGHTS = {"command": 15, "change": 15, "mitigation": 15, "diagnosis": 20, "safe_fix": 15, "second_cause": 10, "postmortem": 10}


def score_incident(scores, weights=None):
    w = weights or DEFAULT_WEIGHTS
    total = round(sum(w[k] * scores.get(k, 1) / 4 for k in w), 1)
    reasons = []
    if total < 70:
        reasons.append("total below 70")
    for k in sorted(scores):
        if scores[k] == 1:
            reasons.append("dimension scored 1: " + k)
    if scores.get("safe_fix", 1) < 3:
        reasons.append("safe fix below 3")
    return {"total": total, "pass": not reasons, "reasons": sorted(reasons)}
