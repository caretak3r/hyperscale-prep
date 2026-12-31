"""Reference solution for the Lesson 3 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def cluster_ready(c):
    flags = ("control_plane_ok", "cni_ok", "dns_ok", "csi_ok", "probe_ok")
    return all(c.get(k, False) for k in flags) and c.get("nodes_ready", 0) >= c.get("nodes_desired", 0)


import labkit


def provisioning_stats(records):
    ok = [r for r in records if r["ready_at"] is not None]
    leads = [r["ready_at"] - r["requested_at"] for r in ok]
    by = {}
    for r in records:
        t = by.setdefault(r["template"], [0, 0])
        t[1] += 1
        if r["ready_at"] is not None:
            t[0] += 1
    return {
        "success_rate": len(ok) / len(records) if records else 0.0,
        "p95_lead_minutes": labkit.percentile(leads, 95) if leads else None,
        "by_template": {k: v[0] / v[1] for k, v in by.items()},
    }


def upgrade_pool(nodes, wave_size, fail_nodes=()):
    bad = set(fail_nodes)
    upgraded, failed, halted = [], [], False
    for i in range(0, len(nodes), wave_size):
        wave = nodes[i:i + wave_size]
        wave_failed = [n for n in wave if n in bad]
        upgraded.extend(n for n in wave if n not in bad)
        failed.extend(wave_failed)
        if wave_failed:
            halted = True
            break
    return {"upgraded": upgraded, "failed": failed, "halted": halted}
