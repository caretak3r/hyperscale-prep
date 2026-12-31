"""Reference solution for the Lesson 49 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def cardinality(metric):
    n = 1
    for v in metric.get("label_values", {}).values():
        n *= v
    if metric.get("type") == "histogram":
        n *= metric.get("buckets", 10) + 3
    return n


def label_impact(metric, budget):
    series = cardinality(metric)
    impact = []
    for label, v in metric.get("label_values", {}).items():
        impact.append((label, series // v if v else series))
    impact.sort(key=lambda x: (x[1], x[0]))
    return {"series": series, "over_budget": series > budget, "impact": impact}


import math


def pipeline_health(total_series, per_shard_limit, remote):
    sent = remote.get("sent_samples", 0)
    return {
        "shards": max(1, math.ceil(total_series / per_shard_limit)),
        "lag_ok": remote.get("lag_s", 0) <= 60,
        "failure_ratio": remote.get("failed_samples", 0) / sent if sent else 0.0,
        "double_counting": not remote.get("ha_replicas_deduplicated", True),
    }
