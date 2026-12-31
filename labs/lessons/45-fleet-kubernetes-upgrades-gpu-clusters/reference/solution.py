"""Reference solution for the Lesson 45 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def _minor(v):
    return int(v.split(".")[1])


def skew_check(apiserver, kubelets, max_minor_skew=3):
    a = _minor(apiserver)
    out = {"control_plane_minor": a}
    for k in kubelets:
        m = _minor(k)
        if m > a:
            out[k] = "newer_than_apiserver"
        elif a - m > max_minor_skew:
            out[k] = "too_old"
        else:
            out[k] = "ok"
    return out


def deprecated_apis(manifests, target_minor):
    blocked, warning, ok = [], [], 0
    for m in manifests:
        r = m.get("removed_in_minor")
        if r is None:
            ok += 1
        elif r <= target_minor:
            blocked.append(m["name"])
        else:
            warning.append(m["name"])
    return {"blocked": sorted(blocked), "warning": sorted(warning), "ok": ok}


def drain_plan(nodes, checkpoint_interval_min):
    out = []
    for n in nodes:
        if n.get("pdb_allowed_disruptions", 1) == 0:
            action = "blocked_by_pdb"
        elif n.get("gang") and n.get("gang_size", 0) >= 64 and n.get("job_minutes_since_checkpoint", 0) > checkpoint_interval_min / 2:
            action = "checkpoint_and_yield_gang"
        elif n.get("gang"):
            action = "drain_with_gang_restart"
        else:
            action = "drain"
        out.append({"name": n["name"], "action": action})
    return out
