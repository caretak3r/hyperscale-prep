"""Reference solution for the Lesson 29 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


import math


def optimal_interval(checkpoint_seconds, mtbf_seconds):
    young = math.sqrt(2 * checkpoint_seconds * mtbf_seconds)
    return {"young": young, "daly": young + checkpoint_seconds}


def training_goodput(total_seconds, failures, checkpoint_seconds, interval_seconds, restart_seconds):
    overhead = total_seconds / interval_seconds * checkpoint_seconds
    lost = failures * interval_seconds / 2
    restart = failures * restart_seconds
    useful = max(0.0, total_seconds - overhead - lost - restart)
    return {"overhead_seconds": overhead, "lost_seconds": lost, "restart_total_seconds": restart, "goodput": useful / total_seconds}


import statistics


def detect_stragglers(step_times, slow_ratio=1.3, timeout_ratio=5.0):
    med = {r: statistics.median(v) for r, v in step_times.items() if v}
    fleet = statistics.median(med.values()) if med else 0
    out = {}
    for r, v in step_times.items():
        if not v:
            out[r] = "failed"
        elif fleet and med[r] > timeout_ratio * fleet:
            out[r] = "timeout"
        elif fleet and med[r] > slow_ratio * fleet:
            out[r] = "straggler"
        else:
            out[r] = "ok"
    return out
