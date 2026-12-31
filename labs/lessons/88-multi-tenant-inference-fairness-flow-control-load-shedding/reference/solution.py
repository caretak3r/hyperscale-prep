"""Reference solution for the Lesson 88 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""


def deficit_pick(queues, deficits, quantum):
    served = []
    for t in sorted(queues):
        q = queues[t]
        if not q:
            deficits[t] = 0
            continue
        deficits[t] = deficits.get(t, 0) + quantum
        while q and q[0] <= deficits[t]:
            cost = q.pop(0)
            deficits[t] -= cost
            served.append((t, cost))
    return served


def admit(queue_tokens, tenant_tokens, tenant_limit, global_limit):
    if tenant_tokens > tenant_limit:
        return "reject-tenant"
    if queue_tokens > global_limit:
        return "shed"
    return "admit"


def shed_order(requests):
    ordered = sorted(requests, key=lambda r: (-r["priority"], r["age_s"], r["id"]))
    return [r["id"] for r in ordered]


def fairness_index(throughputs):
    if not throughputs:
        return 1.0
    s = sum(throughputs)
    sq = sum(x * x for x in throughputs)
    if sq == 0:
        return 1.0
    return s * s / (len(throughputs) * sq)
