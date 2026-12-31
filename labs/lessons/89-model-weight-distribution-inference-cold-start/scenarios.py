"""Scenarios for the Lesson 89 lab: weight distribution and inference cold start.

Arithmetic and a small discrete simulation of pulls. It does not move real
weights, run a registry, or load a GPU. Bandwidths are assumptions.
"""
import hashlib

import labkit

LOAD_GBPS = 4.0  # host RAM to GPU, GB/s, assumed
SOURCES = {
    # name: (link Gbps, shared?)
    "registry": (10.0, True),
    "regional cache": (25.0, True),
    "node-local disk": (0.0, False),
}
DISK_GBPS = 3.0  # GB/s read from local NVMe, assumed


def transfer(size_gb, source, peers):
    if source == "node-local disk":
        return size_gb / DISK_GBPS
    link, shared = SOURCES[source]
    return impl_download(size_gb, link, peers if shared else 1)


def impl_download(size_gb, link, peers):
    return size_gb * 8 / (link / peers)


def baseline(impl):
    labkit.heading("Baseline: cold start for one replica by model size and source")
    rows = []
    for size in (16, 70, 140, 400):
        row = [f"{size} GB"]
        for source in ("registry", "regional cache", "node-local disk"):
            if source == "node-local disk":
                t = size / DISK_GBPS + size / LOAD_GBPS
            else:
                t = impl.cold_start_seconds(size, "registry", SOURCES[source][0], 1, LOAD_GBPS)
            row.append(round(t, 1))
        rows.append(row)
    labkit.table(rows, ["weights", "registry s", "regional cache s", "node-local disk s"])
    print("Cold start is dominated by moving weights, not by loading the process.")


def drill(impl):
    labkit.heading("Drill A: a scale-out storm pulls the same weights from one registry")
    rows = []
    for peers in (1, 4, 16, 64, 256):
        t = impl.cold_start_seconds(140, "registry", 10.0, peers, LOAD_GBPS)
        rows.append([peers, round(t, 1), round(t / 60, 1)])
    labkit.table(rows, ["concurrent pulls", "cold start s", "cold start min"])
    print("Autoscaling adds replicas exactly when the registry is already busiest.")

    labkit.heading("Drill B: rollout waves limited by source capacity")
    for label, wave, cap in (("wave 32, registry serves 8", 32, 8), ("wave 8, cache serves 32", 8, 32)):
        waves = impl.plan_waves(64, wave, cap)
        link = 10.0 if "registry" in label else 25.0
        per_wave = impl.cold_start_seconds(140, "registry", link, max(waves), LOAD_GBPS)
        print(f"{label}: waves={waves} per wave={round(per_wave)} s total={round(len(waves) * per_wave)} s")

    labkit.heading("Drill C: peer-to-peer distribution, 140 GB")
    rows = []
    for seeders in (1, 2, 4, 8, 16):
        # each new replica can pull from existing seeders; time halves-ish as seeders grow, capped by NIC
        t = impl.download_seconds(140, 25.0, 1) / min(seeders, 4) 
        rows.append([seeders, round(t, 1)])
    labkit.table(rows, ["seeders", "transfer s (illustrative)"])


def security(impl):
    labkit.heading("Security: verify signature and digests before loading weights")
    files = {"model-00001.safetensors": hashlib.sha256(b"w1").hexdigest(),
             "model-00002.safetensors": hashlib.sha256(b"w2").hexdigest()}
    good = {"signer": "release-bot", "signature_ok": True, "files": files}
    cases = [
        ("signed release", good, dict(files)),
        ("blob swapped in cache", good, dict(files, **{"model-00002.safetensors": hashlib.sha256(b"evil").hexdigest()})),
        ("unsigned mirror", dict(good, signer="mirror", signature_ok=False), dict(files)),
        ("partial download", good, {"model-00001.safetensors": files["model-00001.safetensors"]}),
    ]
    rows = []
    for label, m, blobs in cases:
        problems = impl.verify_artifact(m, blobs, {"release-bot"})
        rows.append([label, ", ".join(problems) or "-", "load" if not problems else "REJECT"])
    labkit.table(rows, ["artifact", "problems", "decision"])
    print("A cache hit is not a trust decision. Verify every blob against the signed manifest.")


def sre(impl):
    labkit.heading("SRE: cold-start SLO, 140 GB weights, target 120 s")
    rows = []
    for source, peers in (("registry", 1), ("registry", 32), ("regional cache", 32), ("node-local disk", 32)):
        if source == "node-local disk":
            t = 140 / DISK_GBPS + 140 / LOAD_GBPS
        else:
            t = impl.cold_start_seconds(140, "registry", SOURCES[source][0], peers, LOAD_GBPS)
        rows.append([source, peers, round(t, 1), "meet" if t <= 120 else "MISS"])
    labkit.table(rows, ["source", "concurrent pulls", "cold start s", "120 s SLO"])
    print("Pre-pull weights to node-local disk so a scale-out does not wait on the registry.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
