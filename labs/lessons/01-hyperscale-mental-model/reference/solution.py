"""Reference solution for the Lesson 1 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def cell_ready(cell):
    return all(cell.get(k, False) for k in ("apiserver_ok", "probe_ok", "dns_ok", "cni_ok"))


def fleet_health(cells, slo=0.9995):
    burning = sorted(c["name"] for c in cells if c["api_availability"] < slo)
    regions = {c["region"] for c in cells if c["api_availability"] < slo}
    return {
        "share_in_slo": (len(cells) - len(burning)) / len(cells) if cells else 0.0,
        "burning": burning,
        "correlated": len(burning) >= 2 and len(regions) >= 2,
    }


import math


def plan_waves(cells, unhealthy_after=()):
    names = sorted(c["name"] for c in cells)
    n = len(names)
    cuts = [1, max(1, math.ceil(0.10 * n)), max(1, math.ceil(0.50 * n))]
    bounds, acc = [], 0
    for c in cuts:
        acc = min(n, acc + c)
        if not bounds or acc > bounds[-1]:
            bounds.append(acc)
    if not bounds or bounds[-1] < n:
        bounds.append(n)
    waves, start, halted = [], 0, False
    bad = set(unhealthy_after)
    for end in bounds:
        wave = names[start:end]
        if not wave:
            continue
        waves.append(wave)
        start = end
        upgraded = [x for w in waves for x in w]
        if any(x in bad for x in upgraded):
            halted = True
            break
    return {"waves": waves, "halted": halted, "upgraded": [x for w in waves for x in w]}
