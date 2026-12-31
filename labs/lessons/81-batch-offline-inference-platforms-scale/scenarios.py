"""Scenarios for the Lesson 81 lab: batch deadlines, preemption waste, poison pills and tenant isolation.

Discrete-event simulation of batch shards on a GPU fleet, standard library only.
Throughput per GPU uses the lesson's figures: ~288 output tok/s/GPU online-tuned
and ~850 tok/s/GPU throughput-tuned. This simulation does not run a model or GPU.
"""
import random

import labkit

ONLINE_TPS = 288.0
BATCH_TPS = 850.0


def make_shards(n=240, seed=81, poison=0, scale=1):
    rng = random.Random(seed)
    shards = []
    for i in range(n):
        length = int(rng.lognormvariate(6.2, 0.6))  # output tokens per shard (assumed mix)
        shards.append({"id": i, "tokens": length * scale, "prompt_len": int(rng.lognormvariate(6.5, 0.9)), "poison": False})
    for j in range(poison):
        shards[rng.randrange(n)]["poison"] = True
    return shards


def run_shards(shards, gpus, tps_per_gpu, sorted_by_length=False, preempt_every_s=None, checkpoint_s=None,
               quarantine=True, max_retries=3):
    """Each GPU pulls shards from a queue. Returns stats."""
    queue = sorted(shards, key=lambda s: s["prompt_len"]) if sorted_by_length else list(shards)
    free_at = [0.0] * gpus
    done_tokens = 0
    replayed = 0.0
    busy = 0.0
    quarantined = 0
    finish = 0.0
    kv_pressure_events = 0
    while queue:
        g = min(range(gpus), key=lambda k: free_at[k])
        s = queue.pop(0)
        start = free_at[g]
        if s["poison"]:
            if quarantine:
                quarantined += 1
                free_at[g] = start + 20.0  # one timeout, then dead-letter
            else:
                free_at[g] = start + 4 * 3600.0  # crash-retry loop holds this GPU
            finish = max(finish, free_at[g])
            continue
        work = s["tokens"] / tps_per_gpu
        # unsorted long prompts mixed into big batches cause KV recompute thrash (assumed 25% slowdown)
        if not sorted_by_length and s["prompt_len"] > 4000:
            work *= 1.25
            kv_pressure_events += 1
        extra = 0.0
        if preempt_every_s and checkpoint_s:
            # preemptions that land while this shard runs; each loses on average
            # half a checkpoint interval of work (capped at the shard's own work)
            n_pre = int((start + work) // preempt_every_s) - int(start // preempt_every_s)
            extra = n_pre * min(checkpoint_s, work) / 2.0
        replayed += extra
        busy += work + extra
        free_at[g] = start + work + extra
        done_tokens += s["tokens"]
        finish = max(finish, free_at[g])
    return {"finish_s": finish, "tokens": done_tokens, "replayed_s": replayed, "busy_s": busy,
            "quarantined": quarantined, "kv_pressure": kv_pressure_events}


def baseline(impl):
    """Online-tuned vs throughput-tuned batch workers, and the cost per token."""
    shards = make_shards(scale=400)
    labkit.heading("Baseline: 240 batch shards on 8 GPUs (simulated)")
    rows = []
    for label, tps in (("online-tuned (~288 tok/s/GPU)", ONLINE_TPS), ("throughput-tuned (~850 tok/s/GPU)", BATCH_TPS)):
        r = run_shards(shards, 8, tps, sorted_by_length=tps == BATCH_TPS)
        rows.append([label, round(r["finish_s"] / 60, 1), round(r["tokens"] / r["busy_s"], 1)])
    labkit.table(rows, ["worker tuning", "finish min", "output tok/s/GPU"])
    print()
    print("The lesson: ~288 -> ~850 output tok/s/GPU, $2.89 vs $0.98 per 1M output tokens (2.95x cheaper).")


def drill(impl):
    """Break it: unsorted long prompts, a poison pill, and coarse checkpoints."""
    labkit.heading("Drill A: unsorted prompts mix long contexts into big batches")
    shards = make_shards(scale=400)
    rows = []
    for label, srt in (("arrival order", False), ("sorted by prompt length", True)):
        r = run_shards(shards, 8, BATCH_TPS, sorted_by_length=srt)
        rows.append([label, round(r["finish_s"] / 60, 1), r["kv_pressure"]])
    labkit.table(rows, ["shard order", "finish min", "long-prompt shards slowed"])

    labkit.heading("Drill B: one poison-pill shard")
    shards = make_shards(poison=1, scale=400)
    rows = []
    for label, q in (("no quarantine (crash-retry loop)", False), ("quarantine to dead-letter queue", True)):
        r = run_shards(shards, 8, BATCH_TPS, sorted_by_length=True, quarantine=q)
        rows.append([label, round(r["finish_s"] / 3600, 2), r["quarantined"]])
    labkit.table(rows, ["policy", "finish hours", "quarantined"])
    print("Without quarantine one shard more than doubles the job time and holds a GPU for 4 hours.")

    labkit.heading("Drill C: preemption every 20 minutes (trough reclaim), different checkpoint intervals")
    rows = []
    for ckpt in (1800, 300, 45, 30):
        shards = make_shards(scale=400)
        r = run_shards(shards, 8, BATCH_TPS, sorted_by_length=True, preempt_every_s=1200, checkpoint_s=ckpt)
        rows.append([ckpt, round(r["replayed_s"], 1), labkit.pct(impl.preemption_waste(r["replayed_s"], r["busy_s"]), 2)])
    labkit.table(rows, ["checkpoint interval s", "replayed GPU-s", "preemption waste"])
    print("The lesson keeps waste under 6% with 30-45 s micro-batch checkpoints.")


def security(impl):
    """Hardening: per-tenant cache salts and idempotent output merge."""
    labkit.heading("Security: prefix-cache keys for the same shared prefix")
    rows = []
    for tenant, salt in (("tenant-a", "a3f1"), ("tenant-b", "9c2e"), ("tenant-c", "")):
        try:
            key = impl.cache_key(salt, "prefix-7", [1] * 512)
        except ValueError as e:
            key = f"rejected: {e}"
        rows.append([tenant, salt or "(empty)", key])
    labkit.table(rows, ["tenant", "salt", "cache key"])
    print("Without a per-tenant salt, two tenants with the same prefix share cache entries.")

    labkit.heading("Idempotent merge of at-least-once shard outputs")
    rows_in = [{"batch_id": "b1", "custom_id": "r1", "attempt": 1}, {"batch_id": "b1", "custom_id": "r2", "attempt": 1},
               {"batch_id": "b1", "custom_id": "r2", "attempt": 2}, {"batch_id": "b1", "custom_id": "r3", "attempt": 1},
               {"batch_id": "b1", "custom_id": "r3", "attempt": 2}]
    out = impl.dedupe(rows_in)
    print(f"input rows: {len(rows_in)}  after dedupe on (batch_id, custom_id): {len(out)}")
    labkit.table([[r["batch_id"], r["custom_id"], r["attempt"]] for r in out], ["batch_id", "custom_id", "attempt"])


def sre(impl):
    """SRE check: predicted deadline-cliff ratio through a 24 h window."""
    labkit.heading("SRE: deadline-cliff ratio over a 24 h batch window (simulated)")
    total = 540_000_000  # 540M output tokens in this job (assumed)
    window = 24 * 3600
    rows = []
    for hour, gpus in ((0, 8), (6, 8), (12, 8), (18, 4), (21, 4), (23, 4)):
        elapsed = hour * 3600
        done = min(total, 8 * BATCH_TPS * min(elapsed, 18 * 3600) + 4 * BATCH_TPS * max(0, elapsed - 18 * 3600))
        remaining = total - done
        left = window - elapsed
        ratio = impl.deadline_ratio(remaining, gpus * BATCH_TPS, left) if remaining > 0 else 0.0
        rows.append([hour, gpus, f"{remaining / 1e6:.1f}M", round(left / 3600, 1), round(ratio, 2),
                     "page" if ratio > 1.0 else ("warn" if ratio > 0.8 else "ok")])
    labkit.table(rows, ["hour", "GPUs", "remaining tokens", "hours left", "deadline ratio", "status"])
    print()
    print("Page on the predicted deadline miss and on online-reclaim latency, not on TTFT.")
    print("Keep the contractual 24 h SLA looser than the internal SLO.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
