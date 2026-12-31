"""Reference solution for the Lesson 20 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def admit_quota(queue, workload, cohort_free):
    g = workload["gpus"]
    if queue["used"] + g <= queue["nominal"]:
        queue["used"] += g
        return {"admitted": True, "borrowed": 0, "reason": "quota"}
    needed = queue["used"] + g - queue["nominal"]
    if queue.get("borrowed", 0) + needed <= queue.get("borrowing_limit", 0) and cohort_free >= needed:
        queue["used"] += g
        queue["borrowed"] = queue.get("borrowed", 0) + needed
        return {"admitted": True, "borrowed": needed, "reason": "borrowed"}
    return {"admitted": False, "borrowed": 0, "reason": "insufficient quota"}


def fair_share_order(pending, usage, weights):
    def key(w):
        share = usage.get(w["team"], 0) / weights.get(w["team"], 1)
        return (share, w["submitted"], w["name"])
    return [w["name"] for w in sorted(pending, key=key)]


def gang_admit(workloads, free_gpus):
    admitted, pending = [], []
    for w in workloads:
        need = w["pods"] * w["gpus_per_pod"]
        if need <= free_gpus:
            free_gpus -= need
            admitted.append(w["name"])
        else:
            pending.append(w["name"])
    return {"admitted": admitted, "pending": pending, "free_gpus": free_gpus}
