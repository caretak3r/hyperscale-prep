"""Reference solution for the Lesson 31 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


import math
import statistics


def paired_diff(baseline, candidate, z=1.96):
    d = [c - b for b, c in zip(baseline, candidate)]
    n = len(d)
    mean = sum(d) / n if n else 0.0
    se = statistics.stdev(d) / math.sqrt(n) if n > 1 else 0.0
    return {"mean": mean, "se": se, "low": mean - z * se, "high": mean + z * se, "n": n}


def gate(result, margin=0.02):
    if result["high"] < -margin:
        return "fail"
    if result["low"] >= -margin:
        return "pass"
    return "inconclusive"


def canary_check(stable, canary, max_latency_ratio=1.1, max_error_increase=0.005):
    reasons = []
    if canary["ttft_p99_ms"] > stable["ttft_p99_ms"] * max_latency_ratio:
        reasons.append("ttft")
    if canary["itl_p99_ms"] > stable["itl_p99_ms"] * max_latency_ratio:
        reasons.append("itl")
    if canary["error_rate"] > stable["error_rate"] + max_error_increase:
        reasons.append("errors")
    return {"ok": not reasons, "reasons": sorted(reasons)}
