"""Scenarios for the Lesson 31 lab: paired eval gates and canary checks."""
import random

import labkit


def items(n, base_p, cand_p, seed):
    rng = random.Random(seed)
    b, c = [], []
    for _ in range(n):
        hard = rng.random()
        pb = min(1, max(0, base_p + (0.5 - hard) * 0.6))
        pc = min(1, max(0, cand_p + (0.5 - hard) * 0.6))
        b.append(1 if rng.random() < pb else 0)
        c.append(1 if rng.random() < pc else 0)
    return b, c


def show(impl, label, b, c, margin=0.02):
    r = impl.paired_diff(b, c)
    return [label, r["n"], sum(b) / len(b), sum(c) / len(c), r["mean"], "[%.3f, %.3f]" % (r["low"], r["high"]), impl.gate(r, margin)]


HEAD = ["case", "items", "baseline", "candidate", "paired diff", "95% CI", "gate"]


def baseline(impl):
    """Gate a candidate that is about the same as the baseline."""
    labkit.heading("Baseline: candidate similar to baseline, 20000 items, margin 2 points")
    b, c = items(20000, 0.72, 0.72, 31)
    labkit.table([show(impl, "same quality", b, c)], HEAD)


def drill(impl):
    """Break it: noise flagged as regression, a real regression, and a small benchmark."""
    labkit.heading("Drill A: identical model evaluated twice, 500 items, five seeds")
    rows = []
    for seed in range(5):
        b, c = items(500, 0.7, 0.7, 100 + seed)
        rows.append(show(impl, "seed %d" % seed, b, c, margin=0.0))
    labkit.table(rows, HEAD)
    print("With margin 0, noise around zero can land on either side; margins and intervals keep identical models from being blocked.")

    labkit.heading("Drill B: real regression of about 5 points, 2000 items")
    b, c = items(2000, 0.72, 0.67, 7)
    labkit.table([show(impl, "regressed", b, c)], HEAD)

    labkit.heading("Drill C: small benchmark, 150 items, candidate slightly worse")
    b, c = items(150, 0.72, 0.70, 9)
    labkit.table([show(impl, "small suite", b, c)], HEAD)
    print("A wide interval that crosses the margin is inconclusive: collect more items instead of guessing.")

    labkit.heading("Drill D: canary serving metrics")
    stable = {"ttft_p99_ms": 420, "itl_p99_ms": 28, "error_rate": 0.002}
    rows = []
    for label, can in (("healthy canary", {"ttft_p99_ms": 440, "itl_p99_ms": 29, "error_rate": 0.002}),
                       ("FP8 build slower to first token", {"ttft_p99_ms": 610, "itl_p99_ms": 30, "error_rate": 0.004}),
                       ("errors up", {"ttft_p99_ms": 430, "itl_p99_ms": 28, "error_rate": 0.02})):
        r = impl.canary_check(stable, can)
        rows.append([label, can["ttft_p99_ms"], can["itl_p99_ms"], can["error_rate"], "ok" if r["ok"] else "BLOCK: " + ", ".join(r["reasons"])])
    labkit.table(rows, ["canary", "TTFT p99", "ITL p99", "error rate", "verdict"])


def security(impl):
    """Hardening: eval artifacts and gate integrity."""
    labkit.heading("Security: evaluation gate")
    rows = [("candidate reference", "digest pinned, signature verified", "ok"),
            ("candidate reference", "tag latest", "REVIEW"),
            ("harness and judge", "digest pinned and recorded in verdict", "ok"),
            ("eval dataset", "read-only, access logged, held-out split protected", "ok"),
            ("gate verdict", "signed attestation bound to candidate digest", "ok"),
            ("gate verdict", "written by the training job itself", "REVIEW"),
            ("promotion identity", "separate from training identity", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: gate turnaround, escapes and canary burn."""
    labkit.heading("SRE: SLIs from the lesson")
    rows = [("gate turnaround p95", "42 min"), ("releases", "40"), ("regressions escaped to production", "1"), ("inconclusive verdicts", "3")]
    labkit.table(rows, ["SLI", "value"])
    print("gate escape rate: %s" % labkit.pct(1 / 40))
    stable = {"ttft_p99_ms": 420, "itl_p99_ms": 28, "error_rate": 0.002}
    print("canary vs baseline burn check:", impl.canary_check(stable, {"ttft_p99_ms": 450, "itl_p99_ms": 29, "error_rate": 0.003}))
    print("Example SLOs: gate verdict within 60 min p95; escape rate below 2% of releases; canary TTFT within 10% of stable.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
