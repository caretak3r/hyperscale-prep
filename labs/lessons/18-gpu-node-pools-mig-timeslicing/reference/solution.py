"""Reference solution for the Lesson 18 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def allocate_gpu(request, nodes):
    mode = request["mode"]
    count = request.get("count", 1)
    for node in sorted(nodes, key=lambda n: n["name"]):
        if request.get("sku") and node.get("sku") != request["sku"]:
            continue
        cands = []
        for g in node["gpus"]:
            if not g.get("healthy", True):
                continue
            mig = g.get("mig", [])
            if mode == "whole":
                if not any(s["used"] for s in mig) and g.get("shared_used", 0) == 0 and not g.get("whole_used", False):
                    cands.append(("whole", g, None))
            elif mode == "mig":
                for s in mig:
                    if not s["used"] and s["profile"] == request.get("profile"):
                        cands.append(("mig", g, s))
            elif mode == "shared":
                if not any(s["used"] for s in mig):
                    free = g.get("shared_slots", 0) - g.get("shared_used", 0)
                    for _ in range(max(0, free)):
                        cands.append(("shared", g, None))
        if len(cands) >= count:
            devices = []
            for kind, g, s in cands[:count]:
                if kind == "whole":
                    g["whole_used"] = True
                    devices.append(g["id"])
                elif kind == "mig":
                    s["used"] = True
                    devices.append("%s:%s" % (g["id"], s["profile"]))
                else:
                    g["shared_used"] = g.get("shared_used", 0) + 1
                    devices.append(g["id"])
            return {"node": node["name"], "devices": devices}
    return {"node": None, "devices": []}


def sku_allowed(pod, node):
    req = pod.get("required_sku")
    if req and node.get("labels", {}).get("sku") != req:
        return False
    tol = set(pod.get("tolerations", []))
    for t in node.get("taints", []):
        if t.endswith(":NoSchedule") and t not in tol:
            return False
    return True


import labkit


def gpu_pool_health(gpus, waits):
    healthy = sum(1 for g in gpus if g.get("healthy", True))
    return {
        "healthy_ratio": healthy / len(gpus) if gpus else 0.0,
        "wait_p50": labkit.percentile(waits, 50) if waits else None,
        "wait_p99": labkit.percentile(waits, 99) if waits else None,
    }
