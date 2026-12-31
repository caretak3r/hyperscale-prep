"""Scenarios for the Lesson 42 lab: version tuples, kernel modules and upgrade waves."""
import labkit

T = {"kernel": "6.5.0", "driver": "550.90", "fabric_manager": "550.90", "os_image": "gpu-os-2026.11"}


def node(name, **kw):
    d = dict(T, name=name)
    d.update(kw)
    return d


FLEET = [node("n%02d" % i) for i in range(1, 7)] + [node("n07", kernel="6.8.0"), node("n08", os_image="gpu-os-2026.09"),
                                                   node("n09", driver="535.183", fabric_manager="535.183"), node("n10", kernel="6.8.0")]


def baseline(impl):
    """Tuple drift across the fleet."""
    labkit.heading("Baseline: version-tuple drift")
    r = impl.tuple_drift(FLEET, T)
    labkit.table([[n["name"], n["kernel"], n["driver"], n["fabric_manager"], n["os_image"]] for n in FLEET],
                 ["node", "kernel", "driver", "fabric manager", "OS image"])
    print("drifted: %s; by field: %s; drift ratio %s" % (r["drifted"], r["by_field"], labkit.pct(r["drift_ratio"])))


def drill(impl):
    """Break it: kernel updated without driver rebuild, Secure Boot, and long jobs."""
    labkit.heading("Drill A: module checks after reboot")
    base = {"kernel": "6.5.0", "module_vermagic": "6.5.0", "module_signed": True, "secure_boot": True, "key_enrolled": True,
            "fabric_manager_version": "550.90", "driver": "550.90"}
    cases = [("healthy", base),
             ("kernel updated, module for old kernel", dict(base, kernel="6.8.0")),
             ("Secure Boot, key not enrolled", dict(base, key_enrolled=False)),
             ("fabric manager older than driver", dict(base, fabric_manager_version="535.183")),
             ("module missing", dict(base, module_vermagic=None))]
    rows = []
    for label, n in cases:
        r = impl.module_check(n)
        rows.append([label, "yes" if r["gpus_available"] else "NO (0 GPUs)", "; ".join(r["problems"]) or "-"])
    labkit.table(rows, ["node", "GPUs available", "problems"])
    print("A node can be Ready while the device plugin advertises 0 GPUs.")

    labkit.heading("Drill B: upgrade wave with running jobs, wait limit 60 min")
    nodes = [{"name": "n01", "job": None, "job_remaining_min": 0}, {"name": "n02", "job": "eval-7", "job_remaining_min": 20},
             {"name": "n03", "job": "pretrain-2048gpu", "job_remaining_min": 2880}, {"name": "n04", "job": "finetune-3", "job_remaining_min": 45}]
    plan = impl.plan_wave(nodes, 60)
    labkit.table([[n["name"], n["job"] or "-", n["job_remaining_min"], p["action"]] for n, p in zip(nodes, plan)],
                 ["node", "job", "remaining min", "action"])
    print("Time-box waits so a multi-day job doesn't block the wave for days; checkpoint before draining.")


def security(impl):
    """Hardening: image provenance and boot integrity."""
    labkit.heading("Security: node OS")
    rows = [("node image", "signed, verified at boot", "ok"),
            ("node image", "mutable, packages installed ad hoc", "REVIEW"),
            ("Secure Boot", "enabled, module signing key enrolled", "ok"),
            ("kernel modules", "signed", "ok"),
            ("SSH", "disabled or certificate-based, audited", "ok"),
            ("live patching", "patches signed and tracked", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: drift, wave health and reboot cost."""
    labkit.heading("SRE: SLIs from the lesson")
    r = impl.tuple_drift(FLEET, T)
    print("version-tuple drift: %s of nodes" % labkit.pct(r["drift_ratio"]))
    labkit.table([["upgraded wave", "99.95%", "0.96"], ["not yet upgraded", "99.94%", "0.95"]], ["group", "TTFT within SLO", "training goodput"])
    print("reboot cost for wave: 10 nodes x 8 GPUs x 0.5 h = 40 GPU-hours")
    print("Example SLOs: tuple drift below 5% outside rollout windows; upgraded waves within 1% of baseline SLIs.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
