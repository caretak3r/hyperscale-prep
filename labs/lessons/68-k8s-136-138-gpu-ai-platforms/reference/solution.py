"""Reference solution for the Lesson 68 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def locked_gates(components, gates):
    failing, reasons = [], {}
    for c in components:
        rs = []
        for g, v in c.get("flags", {}).items():
            info = gates.get(g)
            if info and c.get("version", 0) >= info["locked_from"] and v != info["default"]:
                rs.append("gate %s locked since 1.%d" % (g, info["locked_from"]))
        if rs:
            failing.append(c["name"])
            reasons[c["name"]] = sorted(rs)
    ok = sorted(c["name"] for c in components if c["name"] not in reasons)
    return {"failing": sorted(failing), "reasons": reasons, "ok": ok}


def skew_check(apiserver_minor, components, kubelet_skew=3):
    violations, details = [], {}
    for c in components:
        m, k = c["minor"], c["kind"]
        reason = None
        if k == "kubectl":
            if abs(m - apiserver_minor) > 1:
                reason = "outside kubectl skew"
        elif k == "kubelet":
            if m > apiserver_minor:
                reason = "newer than apiserver"
            elif m < apiserver_minor - kubelet_skew:
                reason = "too far behind"
        else:
            if m > apiserver_minor:
                reason = "newer than apiserver"
            elif m < apiserver_minor - 1:
                reason = "too far behind"
        if reason:
            violations.append(c["name"])
            details[c["name"]] = reason
    return {"violations": sorted(violations), "details": details}


def plan_waves(clusters, waves, days_per_wave, bake_days, days_to_eol):
    counts, used = [], 0
    for w in waves:
        n = clusters - used if w == "rest" else w
        counts.append(n)
        used += n
    plan, day = [], 0
    for i, n in enumerate(counts, 1):
        day += days_per_wave
        if i < len(counts):
            day += bake_days
        plan.append({"wave": i, "clusters": n, "finish_day": day})
    return {"plan": plan, "total_days": day, "fits": day <= days_to_eol, "margin_days": days_to_eol - day}
