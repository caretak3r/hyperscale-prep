"""Reference solution for the Lesson 32 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def cohen_kappa(a, b):
    n = len(a)
    if n == 0:
        return 0.0
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    labels = set(a) | set(b)
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labels)
    if pe == 1:
        return 1.0
    return (po - pe) / (1 - pe)


def consistency(offline, online, tolerance=0.03):
    out = {}
    for r in sorted(set(offline) | set(online)):
        if r not in offline or r not in online:
            out[r] = {"offline": offline.get(r), "online": online.get(r), "gap": None, "status": "missing"}
            continue
        gap = online[r] - offline[r]
        if abs(gap) <= tolerance:
            status = "consistent"
        elif gap < 0:
            status = "offline_optimistic"
        else:
            status = "online_better"
        out[r] = {"offline": offline[r], "online": online[r], "gap": gap, "status": status}
    return out


def cache_lookup(cache, request, required=("prompt_digest", "candidate", "judge_digest", "rubric")):
    if any(k not in request or request[k] is None for k in required):
        return {"hit": False, "reason": "missing_key_field"}
    key = tuple(request[k] for k in required)
    if key in cache:
        return {"hit": True, "score": cache[key]}
    return {"hit": False, "reason": "miss"}
