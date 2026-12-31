"""Reference solution for the Lesson 78 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def turn_latency(stages, budget_ms=1200):
    total = sum(stages.values())
    largest = sorted(stages, key=lambda k: (-stages[k], k))[0] if stages else None
    return {"total_ms": total, "budget_ms": budget_ms, "within_budget": total <= budget_ms,
            "over_ms": max(0, total - budget_ms), "largest_stage": largest}


def barge_in(events, detect_ms=120, flush_ms=80):
    import math
    lat = [detect_ms + flush_ms + e.get("buffered_ms", 0) for e in events]
    if not lat:
        return {"stop_latencies": [], "p95_ms": 0, "max_ms": 0}
    s = sorted(lat)
    p95 = s[max(0, math.ceil(0.95 * len(s)) - 1)]
    return {"stop_latencies": lat, "p95_ms": p95, "max_ms": s[-1]}


def slot_capacity(events, capacity):
    active = set()
    leaked = admitted = rejected = peak = 0
    for kind, session in events:
        if kind == "start":
            if len(active) + leaked < capacity:
                active.add(session)
                admitted += 1
            else:
                rejected += 1
        elif kind == "end":
            active.discard(session)
        elif kind == "leak":
            if session in active:
                active.discard(session)
                leaked += 1
        peak = max(peak, len(active) + leaked)
    in_use = len(active) + leaked
    return {"admitted": admitted, "rejected": rejected, "leaked": leaked, "in_use": in_use,
            "saturation": in_use / capacity if capacity else 0.0, "peak": peak}
