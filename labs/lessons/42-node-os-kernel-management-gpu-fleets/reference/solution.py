"""Reference solution for the Lesson 42 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


FIELDS = ("kernel", "driver", "fabric_manager", "os_image")


def tuple_drift(nodes, target):
    drifted, by_field = [], {}
    for n in nodes:
        diff = [f for f in FIELDS if n.get(f) != target.get(f)]
        if diff:
            drifted.append(n["name"])
        for f in diff:
            by_field[f] = by_field.get(f, 0) + 1
    return {"drifted": sorted(drifted), "by_field": by_field, "drift_ratio": len(drifted) / len(nodes) if nodes else 0.0}


def module_check(node):
    problems = []
    unavailable = False
    vm = node.get("module_vermagic")
    if vm is None:
        problems.append("module missing")
        unavailable = True
    elif vm != node["kernel"]:
        problems.append("vermagic mismatch")
        unavailable = True
    if node.get("secure_boot") and (not node.get("module_signed") or not node.get("key_enrolled")):
        problems.append("unsigned module blocked")
        unavailable = True
    if node.get("fabric_manager_version") != node.get("driver"):
        problems.append("fabric manager mismatch")
    return {"gpus_available": not unavailable, "problems": sorted(problems)}


def plan_wave(nodes, wait_limit_min):
    out = []
    for n in nodes:
        if not n.get("job"):
            action = "upgrade_now"
        elif n.get("job_remaining_min", 0) <= wait_limit_min:
            action = "wait_for_job"
        else:
            action = "checkpoint_and_drain"
        out.append({"name": n["name"], "action": action})
    return out
