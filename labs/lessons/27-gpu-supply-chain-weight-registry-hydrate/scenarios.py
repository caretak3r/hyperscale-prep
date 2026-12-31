"""Scenarios for the Lesson 27 lab: hydrate time, disk sizing and checkpoint commits."""
import labkit


def baseline(impl):
    """Hydrate a 70 GB model onto growing fleets."""
    labkit.heading("Baseline: 70 GB weights, origin 10 Gbps, node link 10 Gbps")
    rows = []
    for n in (1, 10, 50, 200, 1000):
        d = impl.hydrate_time(n, 70, 10, 10, "direct")
        p = impl.hydrate_time(n, 70, 10, 10, "p2p")
        rows.append([n, d / 60, p / 60])
    labkit.table(rows, ["nodes", "direct minutes", "P2P minutes"])
    print("Direct pulls share origin bandwidth; P2P adds waves that grow logarithmically with the fleet.")


def drill(impl):
    """Break it: pull storm, disk pressure, and a partial checkpoint."""
    labkit.heading("Drill A: scale-up of 500 nodes pulls directly")
    d = impl.hydrate_time(500, 70, 10, 10, "direct")
    p = impl.hydrate_time(500, 70, 10, 10, "p2p")
    print("direct: %.1f min; P2P: %.1f min" % (d / 60, p / 60))
    blocked = impl.hydrate_time(500, 70, 10, 10, "direct")
    print("If NetworkPolicy blocks peer ports, P2P silently falls back to direct: %.1f min" % (blocked / 60))

    labkit.heading("Drill B: three model versions on a 200 GB NVMe")
    arts = [{"name": "llama-v1", "compressed_gb": 38, "unpacked_gb": 40}, {"name": "llama-v2", "compressed_gb": 38, "unpacked_gb": 40},
            {"name": "llama-v3", "compressed_gb": 40, "unpacked_gb": 42}]
    for keep in (0, 1, 2):
        r = impl.disk_plan(200, arts, keep_old=keep)
        print("keep_old=%d: used %.0f GB, pressure: %s, evict: %s" % (keep, r["used_gb"], r["disk_pressure"], r["evict"] or "none"))
    print("Compressed plus unpacked copies roughly double storage per version.")

    labkit.heading("Drill C: restore after preemption")
    cks = [{"step": 1000, "shards_expected": 64, "shards_written": 64, "committed": True},
           {"step": 1100, "shards_expected": 64, "shards_written": 64, "committed": True},
           {"step": 1200, "shards_expected": 64, "shards_written": 41, "committed": False}]
    labkit.table([[c["step"], "%d/%d" % (c["shards_written"], c["shards_expected"]), c["committed"]] for c in cks], ["step", "shards", "committed"])
    print("restore step: %s (latest directory is 1200, which is partial)" % impl.restorable(cks))


def security(impl):
    """Hardening: registry and artifact integrity."""
    labkit.heading("Security: weight supply chain")
    rows = [("model reference", "digest pinned", "ok"),
            ("model reference", "tag latest or HF main", "REVIEW"),
            ("signature", "verified before load", "ok"),
            ("registry", "private, pull-only for serving identities", "ok"),
            ("registry", "public, serving identity can push", "REVIEW"),
            ("P2P peers", "authenticated peers, node-to-node ports only", "ok"),
            ("weight mount", "read-only", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: cold-start time and preheat freshness."""
    labkit.heading("SRE: SLIs from the lesson (simulated)")
    rows = []
    for label, n, mode in (("warm node, cached", 1, "p2p"), ("10 nodes direct", 10, "direct"), ("200 nodes direct", 200, "direct"), ("200 nodes P2P", 200, "p2p")):
        t = 20 if label.startswith("warm") else impl.hydrate_time(n, 70, 10, 10, mode) + 45
        rows.append([label, t / 60])
    labkit.table(rows, ["case", "pod creation to Ready, minutes"])
    print("cells with release digest preheated before traffic shift: 3 of 4 (75%)")
    print("Example SLOs: p95 pod creation to Ready within the scale-up budget; release digest preheated in 100% of cells before shifting traffic.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
