"""Scenarios for the Lesson 76 lab: recall, freshness, pools and migrations."""
import random

import labkit


def _search(n_docs, k, drop_prob, rng, filtered_share=0.0):
    exact, approx = [], []
    for _ in range(50):
        truth = rng.sample(range(n_docs), k)
        got = []
        for d in truth:
            if rng.random() >= drop_prob and rng.random() >= filtered_share:
                got.append(d)
        while len(got) < k:
            cand = rng.randrange(n_docs)
            if cand not in truth and cand not in got:
                got.append(cand)
        exact.append(truth)
        approx.append(got)
    return approx, exact


def baseline(impl):
    """Healthy retrieval."""
    labkit.heading("Baseline: recall@10 of an ANN index against exact search")
    rng = random.Random(1)
    approx, exact = _search(10000, 10, 0.03, rng)
    print("recall@10: %.3f" % impl.recall_at_k(approx, exact, 10))
    writes = {"s%d" % i: i * 60 for i in range(5)}
    visible = {"s%d" % i: i * 60 + 2 + i for i in range(5)}
    f = impl.freshness_lag(writes, visible)
    print("freshness lag: mean %.1f s, max %.1f s, missing %s" % (f["mean_lag"], f["max_lag"], f["missing"] or "none"))


def drill(impl):
    """Break it: quantization, filters, stale indexes and early alias switches."""
    labkit.heading("Drill A: recall under quantization and selective filters")
    rows = []
    for label, drop, filt in (("float32 index", 0.03, 0.0), ("int8 quantized, rescored", 0.05, 0.0),
                              ("int8 quantized, no rescoring", 0.14, 0.0), ("selective tenant filter", 0.03, 0.35)):
        rng = random.Random(3)
        approx, exact = _search(10000, 10, drop, rng, filt)
        rows.append([label, "%.3f" % impl.recall_at_k(approx, exact, 10)])
    labkit.table(rows, ["index", "recall@10"])

    labkit.heading("Drill B: freshness lag when indexing falls behind")
    rows = []
    for label, delay, missing in (("healthy", 3, 0), ("indexing backlog", 45, 0), ("indexer stalled", 45, 3)):
        writes = {"s%d" % i: i * 60 for i in range(6)}
        visible = {"s%d" % i: (None if i >= 6 - missing else i * 60 + delay) for i in range(6)}
        f = impl.freshness_lag(writes, visible)
        rows.append([label, "%.1f" % f["mean_lag"], "%.1f" % f["max_lag"], ", ".join(f["missing"]) or "-"])
    labkit.table(rows, ["case", "mean lag s", "max lag s", "never visible"])

    labkit.heading("Drill C: re-embedding migration and alias switch")
    rows = []
    for migrated in (0, 250000, 900000, 1000000):
        m = impl.migration_plan(1000000, 120, migrated)
        eta = "-" if m["eta_seconds"] is None else "%.1f h" % (m["eta_seconds"] / 3600)
        rows.append([migrated, labkit.pct(m["progress"]), eta, "yes" if m["can_switch"] else "no"])
    labkit.table(rows, ["migrated docs", "progress", "ETA", "safe to switch alias"])
    print("1,000,000 documents, batch pool embeds 120 documents/s.")


def security(impl):
    """Hardening: tenant isolation."""
    labkit.heading("Security: retrieval tenant isolation")
    rows = [("index tenancy", "tenant id required filter on every query, tenant-aware index", "ok"),
            ("index tenancy", "shared collection filtered only by client-supplied filter", "REVIEW"),
            ("API keys", "separate read-only and write keys from Secrets", "ok"),
            ("embeddings", "treated as sensitive data, encrypted at rest", "ok"),
            ("model source", "digest-pinned weights from a read-only volume, hub offline", "ok"),
            ("deletion", "tenant deletion removes vectors and cached embeddings", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: latency, freshness and recall."""
    labkit.heading("SRE: SLIs from the lesson")
    print("embed latency p95: online query pool 18 ms, batch document pool 240 ms per batch (illustrative)")
    print("rerank latency p95: 65 ms for 50 documents per query (illustrative)")
    rng = random.Random(5)
    approx, exact = _search(10000, 10, 0.04, rng)
    print("retrieval_recall_at_10 canary: %.3f" % impl.recall_at_k(approx, exact, 10))
    f = impl.freshness_lag({"a": 0, "b": 60, "c": 120}, {"a": 4, "b": 63, "c": 125})
    print("retrieval_freshness_lag_seconds: mean %.1f s, max %.1f s" % (f["mean_lag"], f["max_lag"]))
    print("Example SLOs: recall@10 >= 0.95 per collection and space; freshness lag p95 within target; embed latency within target per pool.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
