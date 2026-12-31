"""Scenarios for the Lesson 49 lab: cardinality, sharding and remote write."""
import labkit

DCGM = {"label_values": {"gpu": 8, "node": 2000, "cell": 10}, "type": "gauge"}
INFER = {"label_values": {"model": 20, "cell": 10, "status": 5}, "type": "histogram", "buckets": 12}


def baseline(impl):
    """Cardinality of common metrics."""
    labkit.heading("Baseline: series counts")
    rows = []
    for name, m in (("DCGM gauge per GPU", DCGM), ("inference latency histogram", INFER)):
        rows.append([name, cardinality_str(m), impl.cardinality(m)])
    labkit.table(rows, ["metric", "labels", "series"])


def cardinality_str(m):
    return " x ".join("%s=%d" % kv for kv in m["label_values"].items())


def drill(impl):
    """Break it: per-pod labels, shard limits, and remote-write problems."""
    labkit.heading("Drill A: adding a pod label to the inference histogram")
    rows = []
    for label, pods in (("no pod label", None), ("pod label, 3,000 pods", 3000), ("pod label during rollout, 6,000 pods", 6000)):
        m = dict(INFER, label_values=dict(INFER["label_values"]))
        if pods:
            m["label_values"]["pod"] = pods
        r = impl.label_impact(m, 2000000)
        rows.append([label, r["series"], r["over_budget"], ", ".join("%s->%d" % x for x in r["impact"][:2])])
    labkit.table(rows, ["case", "series", "over 2M budget", "largest reductions if dropped"])
    print("During a rollout, old and new pods both exist, doubling the pod label values.")

    labkit.heading("Drill B: sharding")
    total = impl.cardinality(DCGM) * 30 + impl.cardinality(dict(INFER, label_values=dict(INFER["label_values"], pod=3000)))
    r = impl.pipeline_health(total, 2000000, {"lag_s": 10, "sent_samples": 1000})
    print("total series %d; shards needed at 2M series per shard: %d" % (total, r["shards"]))

    labkit.heading("Drill C: remote write and HA replicas")
    rows = []
    for label, remote in (("healthy", {"lag_s": 8, "failed_samples": 0, "sent_samples": 100000, "ha_replicas_deduplicated": True}),
                          ("remote slow", {"lag_s": 240, "failed_samples": 0, "sent_samples": 100000, "ha_replicas_deduplicated": True}),
                          ("rate limited", {"lag_s": 90, "failed_samples": 4000, "sent_samples": 100000, "ha_replicas_deduplicated": True}),
                          ("HA replicas not deduplicated", {"lag_s": 8, "failed_samples": 0, "sent_samples": 100000, "ha_replicas_deduplicated": False})):
        h = impl.pipeline_health(1000000, 2000000, remote)
        rows.append([label, remote["lag_s"], h["lag_ok"], labkit.pct(h["failure_ratio"]), h["double_counting"]])
    labkit.table(rows, ["case", "lag s", "lag ok", "failed samples", "double counting"])


def security(impl):
    """Hardening: telemetry data."""
    labkit.heading("Security: observability pipeline")
    rows = [("metric labels", "no prompts, tokens or user IDs", "ok"),
            ("metric labels", "request IDs or user emails", "REVIEW"),
            ("remote write", "TLS, authenticated tenants", "ok"),
            ("object storage", "encrypted, private", "ok"),
            ("dashboards", "SSO, role-based access", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: freshness, completeness and cardinality budget."""
    labkit.heading("SRE: SLIs from the lesson")
    h = impl.pipeline_health(3000000, 2000000, {"lag_s": 15, "failed_samples": 20, "sent_samples": 100000, "ha_replicas_deduplicated": True})
    print("remote-write lag ok: %s; failed sample ratio %s; shards %d" % (h["lag_ok"], labkit.pct(h["failure_ratio"]), h["shards"]))
    m = dict(INFER, label_values=dict(INFER["label_values"], pod=3000))
    r = impl.label_impact(m, 2000000)
    print("inference histogram with pod label: %d series, over budget: %s" % (r["series"], r["over_budget"]))
    print("Example SLOs: remote-write lag below 60 s; failed samples below 0.1%; head series within budget.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
