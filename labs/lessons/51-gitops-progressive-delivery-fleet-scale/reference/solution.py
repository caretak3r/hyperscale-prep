"""Reference solution for the Lesson 51 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def generate_apps(clusters, selector, previous_apps=(), prune=True):
    apps = sorted("app-" + c["name"] for c in clusters if all(c.get("labels", {}).get(k) == v for k, v in selector.items()))
    gone = sorted(set(previous_apps) - set(apps))
    deleted = gone if prune else []
    orphaned = [] if prune else gone
    mass = bool(previous_apps) and len(deleted) > len(previous_apps) / 2
    return {"apps": apps, "deleted": deleted, "orphaned": orphaned, "mass_deletion": mass}


def detect_drift(desired, live):
    drifted = sorted(k for k in desired if k in live and desired[k] != live[k])
    missing = sorted(k for k in desired if k not in live)
    extra = sorted(k for k in live if k not in desired)
    return {"drifted": drifted, "missing": missing, "extra": extra, "in_sync": not (drifted or missing or extra)}


def _reasons(a):
    r = []
    if not a.get("synced"):
        r.append("not synced")
    if not a.get("healthy"):
        r.append("unhealthy")
    if a.get("error_rate", 0) > 0.01:
        r.append("error rate")
    if a.get("p99_ms", 0) > 1000:
        r.append("p99 latency")
    return sorted(r)


def promote(rings, analysis):
    deployed, halted, reasons = [], None, {}
    for i, ring in enumerate(rings):
        if i > 0:
            prev = rings[i - 1]
            pr = _reasons(analysis.get(prev, {}))
            if pr:
                halted = prev
                reasons[prev] = pr
                break
        deployed.append(ring)
    if deployed and halted is None:
        last = deployed[-1]
        lr = _reasons(analysis.get(last, {}))
        if lr:
            reasons[last] = lr
    return {"deployed": deployed, "halted_after": halted, "reasons": reasons}
