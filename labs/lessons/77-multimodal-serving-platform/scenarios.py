"""Scenarios for the Lesson 77 lab: media admission, encoder caches and EPD capacity."""
import random

import labkit

POLICY = {"allowed_hosts": ["media.example.com", "cdn.example.com"], "max_redirects": 0, "max_bytes": 10_000_000,
          "max_pixels": 4_000_000, "max_items": 4}


def baseline(impl):
    """Normal media requests."""
    labkit.heading("Baseline: media admission")
    rows = []
    for label, item in (("allowed host, 1024x1024", {"host": "media.example.com", "bytes": 800_000, "width": 1024, "height": 1024}),
                        ("uploaded image, 512x512", {"bytes": 200_000, "width": 512, "height": 512, "items": 2})):
        r = impl.admit_media(item, POLICY)
        rows.append([label, "admit" if r["admitted"] else "reject", ", ".join(r["reasons"]) or "-"])
    labkit.table(rows, ["request", "decision", "reasons"])
    c = impl.epd_capacity(20, 1, 25, 30000, 1100, 60, 2500, 200)
    print("EPD capacity for 20 requests/s with 1 image each: encoder %d, prefill %d, decode %d, total %d GPUs" % (
        c["encoder"], c["prefill"], c["decode"], c["total"]))


def drill(impl):
    """Break it: hostile media, shared caches and skewed mixes."""
    labkit.heading("Drill A: hostile or oversized media")
    rows = []
    for label, item in (("metadata address", {"host": "169.254.169.254", "width": 640, "height": 480}),
                        ("allowlisted host redirects", {"host": "cdn.example.com", "redirects": 1}),
                        ("decompression bomb 30000x30000", {"bytes": 900_000, "width": 30000, "height": 30000}),
                        ("oversized upload", {"bytes": 50_000_000, "width": 1024, "height": 768}),
                        ("20 images in one request", {"items": 20, "width": 512, "height": 512})):
        r = impl.admit_media(item, POLICY)
        rows.append([label, "admit" if r["admitted"] else "reject", ", ".join(r["reasons"]) or "-"])
    labkit.table(rows, ["request", "decision", "reasons"])

    labkit.heading("Drill B: encoder cache with and without tenant isolation")
    rng = random.Random(4)
    shared_media = ["logo", "banner"]
    reqs = []
    for i in range(600):
        tenant = rng.choice(["tenant-a", "tenant-b", "tenant-c"])
        digest = rng.choice(shared_media) if rng.random() < 0.3 else "img-%d" % rng.randrange(40)
        reqs.append((tenant, digest))
    rows = []
    for label, iso in (("isolated by tenant", True), ("shared across tenants", False)):
        c = impl.encoder_cache(reqs, 32, isolate_tenants=iso)
        rows.append([label, c["hits"], c["misses"], c["cross_tenant_hits"], c["evictions"], "%.0f" % c["encoder_ms"]])
    labkit.table(rows, ["cache", "hits", "misses", "cross-tenant hits", "evictions", "encoder ms"])
    print("Cross-tenant hits can leak, through timing, that another tenant processed the same media.")

    labkit.heading("Drill C: images per request change the EPD balance")
    rows = []
    for imgs in (0, 1, 2, 4):
        c = impl.epd_capacity(20, imgs, 25, 30000, 1100, 60, 2500, 200)
        rows.append([imgs, c["encoder"], c["prefill"], c["decode"], c["total"]])
    labkit.table(rows, ["images per request", "encoder GPUs", "prefill GPUs", "decode GPUs", "total GPUs"])


def security(impl):
    """Hardening: media inputs."""
    labkit.heading("Security: multimodal media inputs")
    rows = [("URL fetch", "host allowlist, no redirects, egress proxy blocks private and metadata addresses", "ok"),
            ("URL fetch", "engine fetches any URL the request supplies", "REVIEW"),
            ("budgets", "bytes, pixels, items and duration checked before decode", "ok"),
            ("decoders", "run sandboxed with resource limits", "ok"),
            ("caches", "keys include tenant identity", "ok"),
            ("precomputed embeddings", "validated shapes and sizes like media", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: per-class latency and goodput."""
    labkit.heading("SRE: SLIs from the lesson")
    rows = [["text", "240 ms", "21 ms", "99.2%"], ["image", "780 ms", "23 ms", "97.5%"], ["multi-image", "1,650 ms", "26 ms", "94.1%"]]
    labkit.table(rows, ["class", "TTFT p95", "TPOT p95", "goodput"])
    print("processor cache hit ratio: 31% (illustrative)")
    print("media rejections: host_not_allowed 12, pixels 7, too_many_items 3 (illustrative)")
    print("Example SLOs: per-class TTFT and TPOT within target; goodput per class within target.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
