"""Scenarios for the Lesson 21 lab: a discrete-time continuous batching simulator."""
import random

import labkit

KV_CAPACITY = 60000  # tokens of KV cache
MAX_SEQS = 64


def workload(seed, rate, n=300, long_share=0.1):
    rng = random.Random(seed)
    reqs, t = [], 0.0
    for i in range(n):
        t += rng.expovariate(rate / 1000.0)  # rate per second, time in ms
        prompt = rng.randint(200, 1500)
        out = rng.randint(20, 200)
        if rng.random() < long_share:
            prompt = rng.randint(4000, 8000)
        reqs.append({"id": "req-%03d" % i, "arrival": t, "prompt": prompt, "output_tokens": out,
                     "tokens": prompt + out})
    return reqs


def simulate(impl, reqs, kv_capacity=KV_CAPACITY, max_seqs=MAX_SEQS, admission=True):
    waiting, running, done = [], [], []
    arrivals = sorted(reqs, key=lambda r: r["arrival"])
    idx, now = 0, 0.0
    step = 5.0
    while idx < len(arrivals) or waiting or running:
        while idx < len(arrivals) and arrivals[idx]["arrival"] <= now:
            waiting.append(dict(arrivals[idx]))
            idx += 1
        if admission:
            r = impl.kv_admit([{"id": w["id"], "tokens": w["tokens"]} for w in waiting],
                              [{"id": x["id"], "tokens": x["tokens"]} for x in running], kv_capacity, max_seqs)
            ids = set(r["admitted"])
        else:
            ids = set(w["id"] for w in waiting[: max(0, max_seqs - len(running))])
        newly = [w for w in waiting if w["id"] in ids]
        waiting = [w for w in waiting if w["id"] not in ids]
        for w in newly:
            # prefill: 0.05 ms per prompt token, plus interference from the batch
            w["first_token"] = now + 20 + 0.05 * w["prompt"] + 0.5 * len(running)
            w["generated"] = 0
            running.append(w)
        if running:
            dt = impl.decode_step_ms(len(running))
            now += dt
            still = []
            for x in running:
                if now >= x["first_token"]:
                    x["generated"] += 1
                if x["generated"] >= x["output_tokens"]:
                    x["finish"] = now
                    done.append(x)
                else:
                    still.append(x)
        else:
            now += step
            if idx < len(arrivals):
                now = max(now, arrivals[idx]["arrival"])
        if running:
            running = still
        if now > 10_000_000:
            break
    return done


def report(impl, done, title):
    labkit.heading(title)
    m = impl.request_metrics(done, 1000, 50)
    labkit.table([[len(done), m["ttft_p50"], m["ttft_p99"], m["tpot_p99"], labkit.pct(m["goodput"])]],
                 ["completed", "TTFT p50 ms", "TTFT p99 ms", "TPOT p99 ms", "goodput (TTFT<=1s, TPOT<=50ms)"])
    return m


def baseline(impl):
    """Moderate load with KV admission control."""
    report(impl, simulate(impl, workload(21, 8)), "Baseline: 8 requests/s")


def drill(impl):
    """Break it: overload, long prompts, and admission control turned off."""
    report(impl, simulate(impl, workload(21, 8)), "Drill A: baseline 8 requests/s")
    report(impl, simulate(impl, workload(21, 20)), "Drill A: overload 20 requests/s")
    report(impl, simulate(impl, workload(21, 8, long_share=0.4)), "Drill B: 40% long prompts")
    labkit.heading("Drill C: admission control off at 20 requests/s")
    done = simulate(impl, workload(21, 20), admission=False)
    report(impl, done, "No KV admission control")
    print("Without admission control the engine admits more than the KV cache holds; in a real engine this causes preemptions or out-of-memory crashes.")
    over = [r for r in done]
    print("Requests completed: %d" % len(over))


def security(impl):
    """Hardening: serving identity, gateway limits and prefix cache isolation."""
    labkit.heading("Security: inference serving checks")
    rows = [("inference service account", "GetObject on prod weights only", "ok"),
            ("inference service account", "s3:PutObject on weight buckets", "REVIEW"),
            ("gateway", "auth and per-tenant rate limits before KV admission", "ok"),
            ("gateway", "open endpoint, no rate limit", "REVIEW"),
            ("prefix cache", "shared across tenants without tenant in cache key", "REVIEW")]
    labkit.table(rows, ["component", "configuration", "verdict"])
    print("\nA shared prefix cache can leak timing information across tenants; include the tenant in cache keys or isolate caches.")


def sre(impl):
    """SRE check: TTFT, TPOT, goodput and KV usage."""
    labkit.heading("SRE: SLIs from the lesson")
    rows = []
    for rate in (4, 8, 12, 16, 20):
        done = simulate(impl, workload(21, rate))
        m = impl.request_metrics(done, 1000, 50)
        rows.append([rate, m["ttft_p99"], m["tpot_p99"], labkit.pct(m["goodput"])])
    labkit.table(rows, ["requests/s", "TTFT p99 ms", "TPOT p99 ms", "goodput"])
    print("\nExample SLOs: TTFT p99 <= 1 s and TPOT p99 <= 50 ms; goodput is the share of requests meeting both.")
    print("Watch KV cache usage and waiting requests as leading indicators. Simulation results, not measurements.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
