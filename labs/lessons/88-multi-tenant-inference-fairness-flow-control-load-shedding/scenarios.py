"""Scenarios for the Lesson 88 lab: multi-tenant fairness, flow control and load shedding.

A discrete-event simulation of one shared inference queue in tokens. It does not
run a model, a gateway or a GPU; service rates are assumptions chosen so the
policies separate clearly.
"""
import random

import labkit

CAPACITY = 40_000  # tokens of service per second, shared by all tenants
TENANTS = {
    "tenant-a": {"rate": 6.0, "cost": (200, 600), "priority": 0},
    "tenant-b": {"rate": 6.0, "cost": (200, 600), "priority": 1},
    "noisy": {"rate": 4.0, "cost": (4000, 8000), "priority": 2},
}
SECONDS = 120


def traffic(noisy_multiplier=1.0, seed=88):
    rng = random.Random(seed)
    events = []
    for t, cfg in TENANTS.items():
        rate = cfg["rate"] * (noisy_multiplier if t == "noisy" else 1.0)
        now = 0.0
        while True:
            now += rng.expovariate(rate)
            if now > SECONDS:
                break
            events.append((now, t, rng.randint(*cfg["cost"]), cfg["priority"]))
    events.sort()
    return events


def simulate(impl, policy, noisy_multiplier=1.0, tenant_limit=60_000, global_limit=200_000):
    events = traffic(noisy_multiplier)
    queues = {t: [] for t in TENANTS}  # each item: [arrival, remaining, cost, priority]
    deficits = {}
    done = {t: [] for t in TENANTS}
    rejected = {t: 0 for t in TENANTS}
    shed = {t: 0 for t in TENANTS}
    admitted_tokens = {t: 0 for t in TENANTS}
    dt = 0.05
    i = 0
    now = 0.0
    rr = 0
    while now < SECONDS + 60:
        while i < len(events) and events[i][0] <= now:
            at, t, cost, pr = events[i]
            i += 1
            queued = sum(sum(x[2] for x in q) for q in queues.values())
            mine = sum(x[2] for x in queues[t]) + cost
            decision = "admit"
            if policy in ("tenant-limit", "drr+limits"):
                decision = impl.admit(queued, mine, tenant_limit, global_limit)
            if decision == "reject-tenant":
                rejected[t] += 1
            elif decision == "shed":
                shed[t] += 1
            else:
                queues[t].append([at, cost, cost, pr])
        budget = CAPACITY * dt
        if policy == "fifo":
            heads = [(q[0][0], t) for t, q in queues.items() if q]
            while budget > 0 and heads:
                heads.sort()
                _, t = heads[0]
                item = queues[t][0]
                take = min(budget, item[1])
                item[1] -= take
                budget -= take
                if item[1] <= 0:
                    done[t].append(now - item[0])
                    queues[t].pop(0)
                    heads = [(q[0][0], tt) for tt, q in queues.items() if q]
                else:
                    break
        else:
            active = [t for t in sorted(queues) if queues[t]]
            while budget > 0 and active:
                share = budget / len(active)
                progressed = False
                for t in list(active):
                    item = queues[t][0]
                    take = min(share, item[1])
                    if take > 0:
                        progressed = True
                    item[1] -= take
                    budget -= take
                    if item[1] <= 0:
                        done[t].append(now - item[0])
                        queues[t].pop(0)
                active = [t for t in sorted(queues) if queues[t]]
                if not progressed:
                    break
        now += dt
        if i >= len(events) and not any(queues.values()):
            break
    return done, rejected, shed


def summarize(impl, done, rejected, shed):
    rows = []
    thr = []
    for t in TENANTS:
        lat = sorted(done[t])
        p99 = labkit.percentile(lat, 99) if lat else 0.0
        rows.append([t, len(lat), rejected[t], shed[t], round(p99, 2)])
        thr.append(len(lat))
    return rows, impl.fairness_index(thr)


def baseline(impl):
    labkit.heading("Baseline: shared FIFO vs per-tenant fair sharing, normal load")
    for policy in ("fifo", "fair"):
        done, rej, shed = simulate(impl, policy)
        rows, j = summarize(impl, done, rej, shed)
        print(f"policy={policy}  Jain fairness={j:.3f}")
        labkit.table(rows, ["tenant", "completed", "rejected", "shed", "p99 latency s"])
        print()
    print("FIFO looks fine until one tenant sends long requests.")


def drill(impl):
    labkit.heading("Drill: the noisy tenant sends 4x its usual long requests")
    for policy in ("fifo", "fair", "tenant-limit"):
        done, rej, shed = simulate(impl, policy, noisy_multiplier=4.0)
        rows, j = summarize(impl, done, rej, shed)
        print(f"policy={policy}  Jain fairness={j:.3f}")
        labkit.table(rows, ["tenant", "completed", "rejected", "shed", "p99 latency s"])
        print()
    labkit.heading("Deficit round robin: one round, quantum 1,000 tokens")
    queues = {"tenant-a": [400, 500], "noisy": [6000], "tenant-b": [300]}
    deficits = {}
    for rnd in range(1, 7):
        served = impl.deficit_pick(queues, deficits, 1000)
        print(f"round {rnd}: served={served} deficits={ {k: int(v) for k, v in deficits.items()} }")


def security(impl):
    labkit.heading("Security: shedding order protects high-priority and already-waiting requests")
    reqs = [
        {"id": "soc-alert", "priority": 0, "age_s": 0.2},
        {"id": "chat-old", "priority": 1, "age_s": 12.0},
        {"id": "chat-new", "priority": 1, "age_s": 0.5},
        {"id": "batch-eval", "priority": 2, "age_s": 40.0},
        {"id": "batch-new", "priority": 2, "age_s": 0.1},
    ]
    order = impl.shed_order(reqs)
    labkit.table([[n + 1, rid] for n, rid in enumerate(order)], ["shed order", "request"])
    print("Tenant identity must come from the authenticated token, never from a request header the client controls.")


def sre(impl):
    labkit.heading("SRE: goodput and fairness as the noisy tenant grows")
    rows = []
    for mult in (1.0, 2.0, 4.0, 8.0):
        for policy in ("fifo", "tenant-limit"):
            done, rej, shed = simulate(impl, policy, noisy_multiplier=mult)
            rows_t, j = summarize(impl, done, rej, shed)
            victims = [r for r in rows_t if r[0] != "noisy"]
            worst = max(r[4] for r in victims)
            rows.append([mult, policy, round(j, 3), worst, sum(r[2] + r[3] for r in rows_t)])
    labkit.table(rows, ["noisy x", "policy", "Jain fairness", "worst victim p99 s", "rejected+shed"])
    print("An SLO per tenant catches a noisy neighbor that a fleet-wide average hides.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
