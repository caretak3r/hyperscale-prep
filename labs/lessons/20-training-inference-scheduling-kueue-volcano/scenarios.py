"""Scenarios for the Lesson 20 lab: quota, borrowing, fair share and gang admission."""
import random

import labkit


def baseline(impl):
    """Admit workloads within quota and by borrowing."""
    labkit.heading("Baseline: team-a ClusterQueue, nominal 8 GPUs, borrowing limit 4")
    q = {"nominal": 8, "used": 0, "borrowing_limit": 4, "borrowed": 0}
    cohort_free = 6
    rows = []
    for name, g in (("train-1", 4), ("train-2", 4), ("train-3", 2), ("train-4", 4)):
        r = impl.admit_quota(q, {"gpus": g}, cohort_free - q["borrowed"])
        rows.append([name, g, r["admitted"], r["borrowed"], r["reason"], "%d/%d" % (q["used"], q["nominal"])])
    labkit.table(rows, ["workload", "GPUs", "admitted", "borrowed", "reason", "used/nominal"])


def drill(impl):
    """Break it: borrowing exhausted, unfair ordering, and a gang that doesn't fit."""
    labkit.heading("Drill A: cohort has no free quota")
    q = {"nominal": 8, "used": 8, "borrowing_limit": 4, "borrowed": 0}
    r = impl.admit_quota(q, {"gpus": 2}, 0)
    print("admitted: %s; reason: %s" % (r["admitted"], r["reason"]))

    labkit.heading("Drill B: FIFO versus fair share")
    pending = [{"name": "a-3", "team": "a", "submitted": 3}, {"name": "a-4", "team": "a", "submitted": 4},
               {"name": "b-5", "team": "b", "submitted": 5}, {"name": "c-6", "team": "c", "submitted": 6}]
    usage = {"a": 12, "b": 0, "c": 2}
    fifo = [w["name"] for w in sorted(pending, key=lambda w: w["submitted"])]
    print("FIFO order:       %s" % ", ".join(fifo))
    print("fair-share order: %s" % ", ".join(impl.fair_share_order(pending, usage, {"a": 1, "b": 1, "c": 1})))
    print("usage: %s" % usage)
    print("With FIFO, team-a keeps getting in ahead of teams that have used nothing.")

    labkit.heading("Drill C: gang admission with 10 free GPUs")
    ws = [{"name": "train-big", "pods": 8, "gpus_per_pod": 1}, {"name": "train-medium", "pods": 4, "gpus_per_pod": 2},
          {"name": "eval-small", "pods": 2, "gpus_per_pod": 1}]
    r = impl.gang_admit(ws, 10)
    print("admitted: %s" % ", ".join(r["admitted"]))
    print("pending:  %s" % ", ".join(r["pending"]))
    print("free GPUs left: %d" % r["free_gpus"])
    print("train-medium needs 8 GPUs; after train-big takes 8, it waits, and eval-small fits in the remaining 2.")


def security(impl):
    """Hardening: who can change quotas."""
    labkit.heading("Security: queue administration")
    rows = [("platform-team", "create/update ClusterQueue and ResourceFlavor", "ok"),
            ("team-a", "create LocalQueue in its namespace", "ok"),
            ("team-a", "update ClusterQueue nominal quota", "REVIEW"),
            ("queue-admin", "s3:* on weight buckets", "REVIEW")]
    labkit.table(rows, ["subject", "permission", "verdict"])
    print("\nCreating a ClusterQueue grants capacity, so restrict it to the platform team.")
    print("Queue admin rights must not imply access to model weights.")


def sre(impl):
    """SRE check: admission wait per queue and backlog."""
    rng = random.Random(20)
    labkit.heading("SRE: SLIs from the lesson (simulated)")
    rows = []
    for q, scale, pending, inadmissible in (("team-a", 30, 4, 0), ("team-b", 120, 9, 2), ("inference-batch", 10, 1, 0)):
        waits = [rng.expovariate(1 / scale) for _ in range(100)]
        rows.append([q, labkit.percentile(waits, 50), labkit.percentile(waits, 99), pending, inadmissible])
    labkit.table(rows, ["ClusterQueue", "admission wait p50 s", "p99 s", "pending active", "pending inadmissible"])
    print("\nInadmissible workloads won't retry until something changes, such as quota or a ResourceFlavor.")
    print("Example SLOs: admission wait p99 under 10 minutes for training queues. Values are simulated.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
