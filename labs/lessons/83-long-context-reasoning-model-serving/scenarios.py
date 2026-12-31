"""Scenarios for the Lesson 83 lab: long-context prefill cost, chunked prefill and reasoning admission.

Simulations on CPU. Attention and FFN FLOPs use simple formulas for a dense 70B
model (80 layers, d_model 8192); decode step time is assumed. No model or GPU runs.
"""
import random

import labkit

LAYERS = 80
D_MODEL = 8192
PARAMS = 70e9
DECODE_STEP_MS = 28.0  # lesson's interactive decode ITL baseline


def ffn_flops(seq_len):
    return 2 * PARAMS * seq_len


def baseline(impl):
    """Attention vs FFN FLOPs as context grows."""
    labkit.heading("Baseline: prefill FLOPs for a dense 70B model (formula)")
    rows = []
    for L in (2048, 32768, 107_000, 131072, 262144, 1_000_000):
        a = impl.attention_flops(L, LAYERS, D_MODEL)
        f = ffn_flops(L)
        rows.append([L, f"{a:.3e}", f"{f:.3e}", round(a / f, 2)])
    labkit.table(rows, ["prompt tokens", "attention FLOPs", "FFN FLOPs", "attention/FFN"])
    a1 = impl.attention_flops(1_000_000, LAYERS, D_MODEL)
    a100 = impl.attention_flops(100_000, LAYERS, D_MODEL)
    print()
    print(f"1M vs 100K attention FLOPs ratio: {a1 / a100:.1f}x. The lesson: nearly 100x, not 10x.")


def _decode_itl(chunks, decode_tokens_per_step=64):
    """Each scheduler step runs one prefill chunk plus decode tokens.
    Step time grows with the chunk (assumed linear: 28 ms + 0.9 ms per 128 prefill tokens)."""
    itls = []
    for c in chunks:
        step = DECODE_STEP_MS + 0.9 * c / 128.0
        itls.extend([step] * decode_tokens_per_step)
    return itls


def drill(impl):
    """Break it: one long prompt on an interactive worker, and a reasoning burst."""
    labkit.heading("Drill A: a 128K RAG prompt on a colocated interactive worker")
    rows = []
    for label, chunk in (("unchunked (one 131072-token step)", 131072), ("chunked 8192", 8192),
                         ("chunked 2048", 2048), ("chunked 512", 512)):
        chunks = impl.chunk_schedule(131072, chunk)
        itls = _decode_itl(chunks)
        rows.append([label, len(chunks), round(max(itls), 1), round(labkit.percentile(itls, 99), 1)])
    labkit.table(rows, ["prefill mode", "chunks", "worst decode step ms", "decode step p99 ms"])
    print("The lesson: decode ITL spikes from 28 ms to >4,000 ms when one 128K prompt lands unchunked.")

    labkit.heading("Drill B: length-stratified routing")
    rng = random.Random(83)
    counts = {"interactive": 0, "long-prefill": 0}
    for _ in range(1000):
        L = int(rng.lognormvariate(8.0, 1.6))
        counts[impl.route_by_length(L)] += 1
    labkit.table([[k, v] for k, v in counts.items()], ["pool", "requests"])

    labkit.heading("Drill C: reasoning burst, naive admission vs KV-aware admission")
    rows = []
    for label, aware in (("naive admission", False), ("KV-aware admission (10% headroom)", True)):
        cap = 2_000_000
        active = []  # [kv_tokens, growth_per_step, remaining_steps]
        preempt = 0
        rejected = 0
        rng = random.Random(7)
        arrivals = [rng.randrange(400) for _ in range(120)]
        for step in range(400):
            for i, a in enumerate(arrivals):
                if a == step:
                    need = 16000
                    if aware and not impl.admit_by_kv(sum(x[0] for x in active), need * 2, cap, 0.1):
                        rejected += 1
                        continue
                    active.append([need, rng.randint(40, 120), rng.randint(150, 400)])
            for x in active:
                x[0] += x[1]
                x[2] -= 1
            active = [x for x in active if x[2] > 0]
            while sum(x[0] for x in active) > cap and active:
                victim = max(active, key=lambda x: x[0])
                active.remove(victim)
                preempt += 1
        rows.append([label, preempt, rejected])
    labkit.table(rows, ["policy", "preemptions (recompute)", "rejected at admission"])
    print("Naive admission lets sessions in until KV runs out; victims are recomputed while others grow.")


def security(impl):
    """Hardening: chat template integrity and per-tenant cache salts."""
    import hashlib
    labkit.heading("Security: signed chat template")
    approved = "{{- bos_token }}{% for m in messages %}{{ m['content'] }}{% endfor %}{% if enable_thinking %}<think>{% endif %}"
    tampered = approved.replace("{% if enable_thinking %}<think>{% endif %}", "<think>")
    digest = hashlib.sha256(approved.encode()).hexdigest()
    rows = []
    for label, t in (("approved template", approved), ("tampered template", tampered)):
        h = hashlib.sha256(t.encode()).hexdigest()
        rows.append([label, h[:16], "load" if h == digest else "REJECT"])
    labkit.table(rows, ["artifact", "sha256 (first 16)", "decision"])
    print("Tampering with chat_template.jinja can bypass max_thinking_tokens or leak hidden CoT.")
    print("Sign weights, tokenizer and chat template together as one digest-pinned artifact.")


def sre(impl):
    """SRE check: length-bucketed TTFT and reasoning time to first answer token."""
    rng = random.Random(11)
    labkit.heading("SRE: TTFT by prompt-length bucket (simulated)")
    rows = []
    for bucket, base in (("<=2K", 120), ("2K-32K", 900), ("32K-128K", 9000), ("128K-1M", 90000)):
        vals = [base * rng.lognormvariate(0, 0.3) for _ in range(500)]
        rows.append([bucket, round(labkit.percentile(vals, 50)), round(labkit.percentile(vals, 95))])
    labkit.table(rows, ["prompt length", "TTFT p50 ms", "TTFT p95 ms"])
    labkit.heading("Reasoning: time to first thinking token vs first answer token")
    ttftt = [800 * rng.lognormvariate(0, 0.3) for _ in range(500)]
    ttfat = [t + rng.lognormvariate(10.5, 0.6) for t in ttftt]
    labkit.table([["TTFTT", round(labkit.percentile(ttftt, 50)), round(labkit.percentile(ttftt, 95))],
                  ["TTFAT", round(labkit.percentile(ttfat, 50)), round(labkit.percentile(ttfat, 95))]],
                 ["metric", "p50 ms", "p95 ms"])
    print("A fixed TTFAT promise in an SLA lets hard prompts burn the error budget.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
