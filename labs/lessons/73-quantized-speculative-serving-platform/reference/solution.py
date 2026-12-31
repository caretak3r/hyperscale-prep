"""Reference solution for the Lesson 73 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def accuracy_gate(base_score, candidate_score, max_drop=0.01, signed=True):
    drop = base_score - candidate_score
    reasons = []
    if drop > max_drop + 1e-12:
        reasons.append("accuracy drop")
    if not signed:
        reasons.append("unsigned artifact")
    return {"drop": drop, "passed": not reasons, "reasons": sorted(reasons)}


def spec_decode(draft_len, accept_prob, draft_cost=0.2, steps=1000, seed=0):
    import random
    rng = random.Random(seed)
    accepted_total, drafted, tokens = 0, 0, 0
    for _ in range(steps):
        accepted = 0
        for _ in range(draft_len):
            drafted += 1
            if rng.random() < accept_prob:
                accepted += 1
            else:
                break
        accepted_total += accepted
        tokens += accepted + 1
    mean_len = tokens / steps if steps else 0.0
    step_time = 1 + draft_len * draft_cost
    return {"acceptance_rate": accepted_total / drafted if drafted else 0.0, "mean_accept_length": mean_len,
            "speedup": mean_len / step_time, "drafted": drafted}


def choose_draft_len(accept_prob, candidates=(1, 2, 3, 4, 6, 8), draft_cost=0.2):
    results = []
    for k in candidates:
        r = spec_decode(k, accept_prob, draft_cost)
        results.append({"draft_len": k, "speedup": r["speedup"]})
    best = sorted(results, key=lambda x: (-x["speedup"], x["draft_len"]))[0]
    return {"best_len": best["draft_len"], "best_speedup": best["speedup"], "results": results}
