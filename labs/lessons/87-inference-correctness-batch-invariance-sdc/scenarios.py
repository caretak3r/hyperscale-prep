"""Scenarios for the Lesson 87 lab: batch-size nondeterminism, release drift, SDC probes.

Runs real floating-point arithmetic on CPU: the reduction order changes with the
simulated batch shape, like split-K GEMM or split-KV attention. It does not run
GPU kernels, vLLM batch-invariant mode, or real hardware faults.
"""
import hashlib
import json
import math
import random

import labkit


def logits_for(seed, n=512):
    rng = random.Random(seed)
    return [rng.uniform(0.5, 1.5) * (1 if rng.random() < 0.5 else -1) * 10 ** rng.choice([-2, -1, 0, 1, 2]) for _ in range(n)]


def token_from(logit_a, logit_b):
    return "A" if logit_a >= logit_b else "B"


def baseline(impl):
    """Same request, different batch shapes, different reduction orders."""
    labkit.heading("Baseline: one request's logit under different batch shapes")
    a = logits_for(1)
    ref = impl.invariant_reduce(a)
    rows = []
    for batch in (1, 2, 4, 8, 16, 32, 64):
        la = impl.reduce_split(a, batch)
        rows.append([batch, f"{la:.12g}", f"{la - ref:.3e}"])
    labkit.table(rows, ["batch size", "reduced logit", "difference from invariant reduction"])
    print()
    print("Floating-point addition is not associative. Temperature 0 fixes sampling, not arithmetic.")


def drill(impl):
    """Break it: greedy decoding diverges, invariant reduction fixes it, and a release drifts."""
    labkit.heading("Drill A: 1,000 greedy runs of the same prompt at varying batch size")
    rng = random.Random(87)
    outputs = set()
    outputs_inv = set()
    for run in range(1000):
        batch = rng.choice([1, 2, 4, 8, 16, 32, 64])
        toks = []
        toks_inv = []
        for pos in range(24):
            a = logits_for(1000 + pos)
            b = logits_for(5000 + pos)
            la = impl.reduce_split(a, batch)
            lb = impl.reduce_split(b, batch)
            # shift the second logit to sit within float32 rounding noise of the first
            lb = lb + (impl.invariant_reduce(a) - impl.invariant_reduce(b)) + 1e-4 * (((pos * 7) % 5) - 2)
            toks.append(token_from(la, lb))
            ia = impl.invariant_reduce(a)
            ib = impl.invariant_reduce(b)
            ib = ib + (ia - ib) + 1e-4 * (((pos * 7) % 5) - 2)
            toks_inv.append(token_from(ia, ib))
        outputs.add("".join(toks))
        outputs_inv.add("".join(toks_inv))
    labkit.table([["batch-dependent reduction", len(outputs)], ["batch-invariant reduction", len(outputs_inv)]],
                 ["kernel", "unique outputs out of 1,000 runs"])
    print("Thinking Machines Lab saw 80 unique outputs from 1,000 greedy runs, all identical with")
    print("batch-invariant kernels. This toy model shows the same mechanism at smaller scale.")

    labkit.heading("Drill B: release drift against a golden reference")
    golden = [math.sin(i) for i in range(64)]
    rows = []
    for label, cand, tol in (("same engine", list(golden), 1e-6),
                             ("FP8 scale drift", [g + 0.002 * math.cos(i) for i, g in enumerate(golden)], 1e-3),
                             ("new attention backend", [g + 1e-7 for g in golden], 1e-6)):
        rows.append([label, tol, "DRIFT" if impl.drift_detected(golden, cand, tol) else "match"])
    labkit.table(rows, ["candidate", "tolerance", "golden gate"])


def security(impl):
    """Hardening: the golden reference is a trust anchor."""
    labkit.heading("Security: signed golden reference")
    golden = {"model": "soc-triage", "logprobs": [round(math.sin(i), 6) for i in range(8)]}
    approved = hashlib.sha256(json.dumps(golden, sort_keys=True).encode()).hexdigest()
    tampered = json.loads(json.dumps(golden))
    tampered["logprobs"][3] = 0.0
    rows = []
    for label, g, writable in (("approved, read-only", golden, False), ("tampered oracle", tampered, False),
                               ("approved, but writable by probes", golden, True)):
        h = hashlib.sha256(json.dumps(g, sort_keys=True).encode()).hexdigest()
        ok = h == approved and not writable
        rows.append([label, h[:16], "use" if ok else "REJECT"])
    labkit.table(rows, ["oracle", "sha256 (first 16)", "decision"])
    print("If an attacker can rewrite the oracle, every correctness check becomes a rubber stamp.")


def sre(impl):
    """SRE check: SDC probes with recurrence and a quarantine cap."""
    labkit.heading("SRE: probe decisions across a fleet (simulated)")
    nodes = {}
    for i in range(200):
        if i == 17:
            nodes[i] = ["ok", "bad", "bad", "bad"]
        elif i % 50 == 3:
            nodes[i] = ["ok", "bad", "ok", "bad"]
        else:
            nodes[i] = ["ok"] * 4
    rows = []
    for label, rec, cap in (("quarantine on first bad", 1, 200), ("2 recurrences", 2, 200), ("2 recurrences, cap 3", 2, 3)):
        q = 0
        held = 0
        for i, h in nodes.items():
            d = impl.quarantine_decision(h, rec, cap, q)
            if d == "quarantine":
                q += 1
            elif d == "hold":
                held += 1
        rows.append([label, q, held])
    labkit.table(rows, ["policy", "quarantined", "held by cap"])

    labkit.heading("Probe false-positive drain storm: a bad fixture marks every node bad")
    storm = {i: ["bad", "bad", "bad"] for i in range(200)}
    for label, cap in (("no cap", 200), ("cap 3", 3)):
        q = 0
        held = 0
        for i, h in storm.items():
            d = impl.quarantine_decision(h, 2, cap, q)
            q += d == "quarantine"
            held += d == "hold"
        print(f"{label}: quarantined={q} held={held}")
    print("ECC protects memory; it doesn't prove the Tensor Core multiplied correctly.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
