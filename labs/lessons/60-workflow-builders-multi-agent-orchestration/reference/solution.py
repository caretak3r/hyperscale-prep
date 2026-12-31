"""Reference solution for the Lesson 60 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def _p99(values):
    import math
    if not values:
        return 0
    s = sorted(values)
    return s[max(0, math.ceil(0.99 * len(s)) - 1)]


def simulate_queue(arrivals, workers, policy="fifo"):
    pending = sorted(arrivals, key=lambda a: a["arrival"])
    waiting = []
    running = []  # (finish, tenant)
    free = workers
    waits = {}
    t = 0.0
    idx = 0
    started_count = 0
    makespan = 0.0
    while started_count < len(pending) or waiting or running:
        # admit arrivals up to t
        while idx < len(pending) and pending[idx]["arrival"] <= t:
            waiting.append(pending[idx])
            idx += 1
        # finish running
        still = []
        for fin, ten in running:
            if fin <= t:
                free += 1
            else:
                still.append((fin, ten))
        running = still
        while free > 0 and waiting:
            if policy == "fair":
                counts = {}
                for _, ten in running:
                    counts[ten] = counts.get(ten, 0) + 1
                waiting.sort(key=lambda a: (counts.get(a["tenant"], 0), a["arrival"]))
            job = waiting.pop(0)
            waits[job["id"]] = t - job["arrival"]
            running.append((t + job["duration"], job["tenant"]))
            free -= 1
            started_count += 1
        # advance time
        nexts = []
        if running:
            nexts.append(min(f for f, _ in running))
        if idx < len(pending):
            nexts.append(pending[idx]["arrival"])
        if not nexts:
            break
        nt = min(nexts)
        if nt <= t and not running:
            nt = t
        makespan = max(makespan, max([f for f, _ in running] or [t]))
        if nt <= t:
            break
        t = nt
    by_tenant = {}
    counts = {}
    for a in pending:
        counts[a["tenant"]] = counts.get(a["tenant"], 0) + 1
        by_tenant.setdefault(a["tenant"], []).append(waits.get(a["id"], 0))
    p99 = {k: _p99(v) for k, v in by_tenant.items()}
    noisiest = max(counts, key=lambda k: (counts[k], k)) if counts else None
    quiet = [v for k, v in p99.items() if k != noisiest]
    return {"waits": waits, "p99_wait_by_tenant": p99, "quiet_p99": max(quiet) if quiet else 0, "makespan": makespan}


def run_agents(graph, start, budget_steps, max_fanout):
    from collections import deque
    queue = deque([start])
    steps = 0
    visits = {}
    stopped = None
    loop = False
    while queue:
        if steps >= budget_steps:
            stopped = "step budget"
            break
        agent = queue.popleft()
        steps += 1
        visits[agent] = visits.get(agent, 0) + 1
        if visits[agent] > 1:
            loop = True
        calls = graph.get(agent, [])
        if len(calls) > max_fanout:
            stopped = "fan-out limit"
            break
        queue.extend(calls)
    return {"steps": steps, "stopped": stopped, "loop": loop, "visited": sorted(visits)}


def isolation_check(workflows):
    findings = {}
    total = sandboxed = 0
    for w in workflows:
        f = []
        n = w.get("code_nodes", 0)
        total += n
        if n > 0 and w.get("code_runner") == "sandboxed":
            sandboxed += n
        if n > 0 and w.get("code_runner") != "sandboxed":
            f.append("code node in builder process")
        if w.get("webhook") and not w.get("webhook_auth"):
            f.append("webhook without auth")
        if w.get("secrets_in_definition"):
            f.append("secrets in workflow definition")
        if f:
            findings[w["id"]] = sorted(f)
    return {"findings": findings, "isolated_fraction": sandboxed / total if total else 1.0}
