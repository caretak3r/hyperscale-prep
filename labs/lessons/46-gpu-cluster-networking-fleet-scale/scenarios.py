"""Scenarios for the Lesson 46 lab: IPAM headroom, RDMA paths and IP leaks."""
import labkit

NODES = [{"node": "gpu-01", "block_size": 64, "used": 30, "leaked": 0}, {"node": "gpu-02", "block_size": 64, "used": 57, "leaked": 0},
         {"node": "gpu-03", "block_size": 64, "used": 64, "leaked": 0}, {"node": "gpu-04", "block_size": 64, "used": 64, "leaked": 12}]


def show(impl, nodes, title):
    labkit.heading(title)
    r = impl.ipam_headroom(nodes)
    labkit.table([[n["node"], n["block_size"], n["used"], r[n["node"]]["free"], r[n["node"]]["leaked"], r[n["node"]]["usable_free"], r[n["node"]]["status"]]
                  for n in nodes], ["node", "block", "used", "free", "leaked", "usable after reconcile", "status"])


def baseline(impl):
    """IP headroom per node."""
    show(impl, NODES, "Baseline: per-node IP blocks of 64")


def drill(impl):
    """Break it: exhaustion, leaked IPs, and RDMA fallback."""
    show(impl, NODES, "Drill A: gpu-03 exhausted, gpu-04 full but with leaked IPs")
    print("Pods on gpu-03 stay ContainerCreating with failed to allocate. gpu-04 recovers 12 IPs after reconciliation.")

    labkit.heading("Drill B: leaked secondary IPs")
    allocs = [{"ip": "192.168.100.%d" % i, "pod": p, "node": "gpu-04"} for i, p in
              enumerate(["train-0", "train-1", "gone-after-node-failure", "train-3", "gone-2", "train-5"], start=10)]
    live = {"train-0", "train-1", "train-3", "train-5"}
    labkit.table([[a["ip"], a["pod"], "live" if a["pod"] in live else "gone"] for a in allocs], ["secondary IP", "pod", "pod state"])
    print("leaked: %s" % impl.find_leaks(allocs, live))

    labkit.heading("Drill C: RDMA path checks")
    pod = {"requests_rdma": True, "needs_ipc_lock": True}
    good = {"rdma_devices": 8, "ipc_lock_allowed": True, "same_numa": True, "mtu": 9000}
    cases = [("healthy RDMA node", good), ("RDMA device not exposed", dict(good, rdma_devices=0)),
             ("IPC_LOCK missing", dict(good, ipc_lock_allowed=False)), ("MTU 1500 on rail", dict(good, mtu=1500)),
             ("NIC on other NUMA node", dict(good, same_numa=False))]
    rows = []
    for label, n in cases:
        r = impl.rdma_path(pod, n)
        bw = 380 if r["transport"] == "rdma" and not r["reasons"] else (150 if r["transport"] == "rdma" else 35)
        rows.append([label, r["transport"], "; ".join(r["reasons"]) or "-", bw])
    labkit.table(rows, ["case", "transport", "reasons", "illustrative all-reduce busBW GB/s"])
    print("Socket fallback can cut all-reduce bandwidth by about 10x.")


def security(impl):
    """Hardening: east-west isolation."""
    labkit.heading("Security: GPU cluster networking")
    rows = [("training namespace", "default-deny NetworkPolicy, allow same job", "ok"),
            ("training namespace", "open east-west", "REVIEW"),
            ("RDMA", "partition keys per trust domain", "ok"),
            ("secondary networks", "not attached to pods that don't need them", "ok"),
            ("IPAM data", "RBAC restricted", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: IPAM headroom and secondary NIC availability."""
    labkit.heading("SRE: SLIs from the lesson")
    r = impl.ipam_headroom(NODES)
    total = sum(n["block_size"] for n in NODES)
    usable = sum(v["usable_free"] for v in r.values())
    print("cluster IPAM headroom: %d of %d (%s)" % (usable, total, labkit.pct(usable / total)))
    print("nodes exhausted: %d" % sum(1 for v in r.values() if v["status"] == "exhausted"))
    print("secondary RDMA NICs allocatable: 30 of 32 (%s)" % labkit.pct(30 / 32))
    print("Example SLOs: IPAM headroom at least 15% per node; secondary NIC availability at least 99%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
