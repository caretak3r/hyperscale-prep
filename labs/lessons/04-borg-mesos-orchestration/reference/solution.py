"""Reference solution for the Lesson 4 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


BANDS = {"prod": 3, "batch": 2, "best-effort": 1}


def free(node):
    return node["cpu"] - sum(p["cpu"] for p in node["pods"])


def schedule(pod, nodes):
    fits = [n for n in nodes if free(n) >= pod["cpu"]]
    if fits:
        node = max(fits, key=lambda n: (free(n), n["name"]))
        node["pods"].append(dict(pod))
        return {"node": node["name"], "victims": [], "pending": False}
    if pod["band"] == "best-effort":
        return {"node": None, "victims": [], "pending": True}
    best = None
    for n in nodes:
        lower = sorted([p for p in n["pods"] if BANDS[p["band"]] < BANDS[pod["band"]]],
                       key=lambda p: (BANDS[p["band"]], -p["cpu"]))
        freed, victims = free(n), []
        for p in lower:
            if freed >= pod["cpu"]:
                break
            freed += p["cpu"]
            victims.append(p["name"])
        if freed >= pod["cpu"]:
            key = (len(victims), n["name"])
            if best is None or key < best[0]:
                best = (key, n, victims)
    if best is None:
        return {"node": None, "victims": [], "pending": True}
    _, node, victims = best
    node["pods"] = [p for p in node["pods"] if p["name"] not in victims]
    node["pods"].append(dict(pod))
    return {"node": node["name"], "victims": victims, "pending": False}


def gang_schedule(gang, nodes):
    tentative = {n["name"]: n["cpu"] - sum(p["cpu"] for p in n["pods"]) for n in nodes}
    assignments = []
    for w in range(gang["workers"]):
        candidates = [name for name, f in tentative.items() if f >= gang["cpu_each"]]
        if not candidates:
            return {"placed": False, "assignments": []}
        pick = max(candidates, key=lambda name: (tentative[name], name))
        tentative[pick] -= gang["cpu_each"]
        assignments.append(pick)
    by_name = {n["name"]: n for n in nodes}
    for w, name in enumerate(assignments):
        by_name[name]["pods"].append({"name": "%s-%d" % (gang["name"], w), "cpu": gang["cpu_each"], "band": "batch"})
    return {"placed": True, "assignments": assignments}


def pending_queue(pod):
    if pod.get("gated"):
        return "gated"
    s = pod.get("seconds_since_failure")
    if s is not None and s < 10:
        return "backoff"
    if not pod.get("fits_somewhere", True):
        return "unschedulable"
    return "active"
