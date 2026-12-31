"""Scenarios for the Lesson 32 lab: judge agreement, offline/online consistency and cache keys."""
import random

import labkit


def labels(n, agree, seed, good=0.85):
    rng = random.Random(seed)
    human, judge = [], []
    for _ in range(n):
        h = "good" if rng.random() < good else "bad"
        human.append(h)
        judge.append(h if rng.random() < agree else ("bad" if h == "good" else "good"))
    return human, judge


def baseline(impl):
    """Agreement between a judge and human labels."""
    labkit.heading("Baseline: judge versus human labels on 400 items")
    rows = []
    for agree in (0.95, 0.85, 0.7):
        h, j = labels(400, agree, 32)
        raw = sum(x == y for x, y in zip(h, j)) / len(h)
        rows.append([agree, labkit.pct(raw), impl.cohen_kappa(h, j)])
    labkit.table(rows, ["judge accuracy", "raw agreement", "Cohen kappa"])
    print("Raw agreement looks high because most answers are good; kappa subtracts chance agreement.")
    labkit.heading("Offline versus online scores")
    r = impl.consistency({"v1": 0.80, "v2": 0.82}, {"v1": 0.79, "v2": 0.81})
    labkit.table([[k, v["offline"], v["online"], v["gap"], v["status"]] for k, v in r.items()], ["release", "offline", "online", "gap", "status"])


def drill(impl):
    """Break it: offline optimistic release, judge drift, and stale cache hits."""
    labkit.heading("Drill A: offline gain that does not show online")
    r = impl.consistency({"v3": 0.81, "v4": 0.85, "v5": 0.84}, {"v3": 0.80, "v4": 0.78, "v5": 0.86})
    labkit.table([[k, v["offline"], v["online"], v["gap"], v["status"]] for k, v in r.items()], ["release", "offline", "online", "gap", "status"])
    print("v4 improved offline by 4 points but dropped online: check distribution shift and whether the served artifact matches.")

    labkit.heading("Drill B: judge provider updates silently")
    rows = []
    for week, agree in ((1, 0.93), (2, 0.92), (3, 0.80), (4, 0.78)):
        h, j = labels(400, agree, 50 + week)
        rows.append([week, impl.cohen_kappa(h, j), "ok" if impl.cohen_kappa(h, j) >= 0.6 else "DRIFT"])
    labkit.table(rows, ["week", "kappa vs human sample", "status"])
    print("Pin the judge by digest and track kappa against a fixed human-labeled sample.")

    labkit.heading("Drill C: judge cache without the prompt digest")
    cache = {("p-old", "cand-7", "judge-a", "rubric-2"): 0.88}
    full = {"prompt_digest": "p-new", "candidate": "cand-7", "judge_digest": "judge-a", "rubric": "rubric-2"}
    print("complete key, new prompt:", impl.cache_lookup(cache, full))
    loose = ("candidate", "judge_digest", "rubric")
    loose_cache = {("cand-7", "judge-a", "rubric-2"): 0.88}
    print("key without prompt digest:", impl.cache_lookup(loose_cache, full, required=loose))
    print("missing field with complete key requirement:", impl.cache_lookup(cache, {k: v for k, v in full.items() if k != "prompt_digest"}))
    print("A loose key returns the score computed for the old prompt.")


def security(impl):
    """Hardening: judge inputs and online samples."""
    labkit.heading("Security: LLM-as-judge")
    rows = [("online samples", "PII redacted before judging, access logged", "ok"),
            ("online samples", "raw prompts with user data sent to external judge", "REVIEW"),
            ("judge model", "digest pinned", "ok"),
            ("judge model", "floating provider tag", "REVIEW"),
            ("judge prompt", "candidate output delimited and treated as data", "ok"),
            ("judge cache", "scoped per tenant", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])
    print("\nCandidate outputs can contain instructions aimed at the judge; keep them as quoted data.")


def sre(impl):
    """SRE check: online quality, agreement and judge service."""
    labkit.heading("SRE: SLIs from the lesson")
    r = impl.consistency({"v3": 0.81, "v4": 0.85}, {"v3": 0.80, "v4": 0.78})
    labkit.table([[k, abs(v["gap"])] for k, v in r.items()], ["release", "offline/online gap"])
    h, j = labels(400, 0.9, 3)
    print("judge kappa vs human sample: %.2f" % impl.cohen_kappa(h, j))
    print("judge service availability: 99.95%; judge queue p95: 1.8 s")
    print("Example SLOs: offline/online gap within 3 points; judge kappa at least 0.6; judge service availability 99.9%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
