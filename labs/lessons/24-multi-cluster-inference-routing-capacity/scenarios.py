"""Scenarios for the Lesson 24 lab: multi-cell routing by admit capacity."""
import labkit


def cell(name, kv=100, q=120, healthy=8, total=8, ttft=300, fabric=True):
    return {"name": name, "kv_seats_free": kv, "queue_headroom": q, "healthy_replicas": healthy, "total_replicas": total,
            "ttft_p99_ms": ttft, "fabric_ok": fabric}


CELLS = [cell("cell-a", kv=120), cell("cell-b", kv=90, q=80), cell("cell-c", kv=60, healthy=6)]


def show(impl, cells, title, draining=()):
    labkit.heading(title)
    w = impl.route_weights(cells, draining=draining)
    rr = 1 / len([c for c in cells if c["name"] not in draining]) if len(cells) > len(draining) else 0
    rows = [[c["name"], c["kv_seats_free"], c["queue_headroom"], "%d/%d" % (c["healthy_replicas"], c["total_replicas"]),
             c["ttft_p99_ms"], impl.cell_admit(c), labkit.pct(w[c["name"]]), labkit.pct(0 if c["name"] in draining else rr)] for c in cells]
    labkit.table(rows, ["cell", "KV seats free", "queue headroom", "healthy", "TTFT p99 ms", "admit", "weight", "round robin"])
    return w


def baseline(impl):
    """Route by admit capacity."""
    show(impl, CELLS, "Baseline: three healthy cells")
    print("Weights follow admit capacity, the minimum of KV seats and queue headroom scaled by healthy replicas.")


def drill(impl):
    """Break it: a brownout cell, a drain, and a retry storm."""
    brown = [CELLS[0], CELLS[1], cell("cell-c", kv=60, healthy=6, ttft=2600)]
    show(impl, brown, "Drill A: cell-c accepts TCP but TTFT p99 is 2.6 s")
    print("A shallow health check would keep sending cell-c its round-robin share.")

    labkit.heading("Drill B: drain cell-a with demand 100 and with demand 150")
    for demand in (100, 150):
        p = impl.failover_plan(CELLS, "cell-a", demand)
        print("demand %d: remaining admit %.1f, fits: %s, weights: %s, retry budget: %d" % (
            demand, p["remaining_admit"], p["fits"], {k: labkit.pct(v) for k, v in p["weights"].items()}, p["retry_budget"]))
    print("If the remaining cells can't absorb the load, shed or brown out deliberately instead of overloading them.")

    labkit.heading("Drill C: retry storm on a dying cell")
    failures = 400
    rows = []
    for label, retries in (("unlimited retries, 2 per failure", failures * 2), ("10% retry budget", 100)):
        rows.append([label, failures, retries, failures + retries])
    labkit.table(rows, ["policy", "failed requests", "retries", "extra load on cells"])
    print("Eject the outlier first, then retry within budget against healthy cells.")


def security(impl):
    """Hardening: router identity and cell boundaries."""
    labkit.heading("Security: multi-cell routing")
    rows = [("router service account", "no weight bucket credentials", "ok"),
            ("router service account", "train SA with PutObject on weights", "REVIEW"),
            ("cell to cell", "default-deny, allow only gateway paths", "ok"),
            ("cell to cell", "open east-west", "REVIEW"),
            ("mesh trust", "separate trust domain per cell", "ok"),
            ("mesh trust", "one shared root for every cell", "REVIEW"),
            ("model release", "digest pinned, readiness on digest", "ok"),
            ("model release", "tag latest, traffic before hydrate", "REVIEW")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: per-cell admit headroom and failover correctness."""
    labkit.heading("SRE: SLIs from the lesson")
    total = sum(impl.cell_admit(c) for c in CELLS)
    labkit.table([[c["name"], impl.cell_admit(c), labkit.pct(impl.cell_admit(c) / total)] for c in CELLS], ["cell", "admit headroom", "share"])
    p = impl.failover_plan(CELLS, "cell-a", 150)
    intended = {k: v for k, v in p["weights"].items()}
    observed = {"cell-a": 0.04, "cell-b": 0.55, "cell-c": 0.41}
    shifted = 1 - observed["cell-a"]
    print("drain cell-a: intended weights %s" % {k: labkit.pct(v) for k, v in intended.items()})
    print("observed traffic share still on cell-a: %s; failover correctness (shifted / intended): %s" % (labkit.pct(observed["cell-a"]), labkit.pct(shifted)))
    print("Example SLOs: 99.9% global availability; each cell TTFT <= 1 s for 99% of requests; drains finish (below 1% traffic) within 5 min.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
