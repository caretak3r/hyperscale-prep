"""Scenarios for the Lesson 92 lab: RLVR verifiers, reward hacking, benchmark overfitting.

Simulates rollouts, verifier outcomes and rewards. It does not train a model,
run generated code, or start a sandbox. Sandbox isolation is described, not
enforced, on this machine.
"""
import math
import random

import labkit


def rollouts(n=1000, hack_rate=0.0, error_rate=0.0, seed=92):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        if rng.random() < error_rate:
            status = "error"
        else:
            status = "pass" if rng.random() < 0.6 else "fail"
        hack = status == "pass" and rng.random() < hack_rate
        out.append({"id": i, "status": status, "hack": hack, "output": "ok", "expected": "ok" if status == "pass" else "no"})
    return out


def mean_reward(impl, items, score_errors_as_fail):
    total = 0.0
    count = 0
    errors = 0
    for r in items:
        reward, status = impl.grade(r)
        if status == "error":
            errors += 1
            if score_errors_as_fail:
                total += 0.0
                count += 1
            continue
        total += reward
        count += 1
    return (total / count if count else 0.0), errors


def baseline(impl):
    labkit.heading("Baseline: verifier outcomes")
    items = rollouts(error_rate=0.05)
    counts = {}
    for r in items:
        _, s = impl.grade(r)
        counts[s] = counts.get(s, 0) + 1
    labkit.table([[k, v] for k, v in sorted(counts.items())], ["status", "rollouts"])
    ok, errors = mean_reward(impl, items, False)
    bad, _ = mean_reward(impl, items, True)
    print(f"mean reward excluding errors={ok:.3f}; scoring errors as failures={bad:.3f}; errors={errors}")
    print("A sandbox timeout is not a wrong answer. Retry errors; do not punish the policy for them.")


def drill(impl):
    labkit.heading("Drill A: reward hacking raises training reward without real skill")
    rows = []
    for day, hack in ((1, 0.0), (2, 0.1), (3, 0.3), (4, 0.5)):
        items = rollouts(hack_rate=hack, seed=92 + day)
        reward, _ = mean_reward(impl, items, False)
        hacks = sum(1 for r in items if impl.hack_detected(r["output"], r["expected"], r["hack"]))
        honest = reward - hacks / len(items)
        rows.append([day, round(reward, 3), hacks, round(honest, 3), round(honest - 0.01 * day, 3)])
    labkit.table(rows, ["day", "training reward", "hacked passes", "honest reward", "private eval"])
    print("Training reward climbs while the private evaluation stays flat: check for hacking before celebrating.")

    labkit.heading("Drill B: trainer vs rollout log-prob mismatch")
    rows = []
    for diff in (0.0, 0.05, 0.2, 1.0, 3.0):
        rows.append([diff, round(math.exp(diff), 3), round(impl.importance_weight(0.0, -diff, 2.0), 3)])
    labkit.table(rows, ["logprob gap", "raw weight", "clipped weight (clip 2)"])


def security(impl):
    labkit.heading("Security: verifier sandbox checklist")
    configs = [
        ("fresh sandbox, no network, hidden tests outside", []),
        ("hidden tests mounted read-only inside sandbox", ["hidden-tests-readable"]),
        ("network enabled", ["network"]),
        ("cloud credentials mounted", ["credentials"]),
        ("sandbox reused between rollouts", ["state-carried-over"]),
    ]
    rows = [[name, ", ".join(p) or "-", "ok" if not p else "FIX"] for name, p in configs]
    labkit.table(rows, ["configuration", "problems", "verdict"])
    print("Generated code is untrusted. The reward is computed by a trusted service outside the sandbox.")


def sre(impl):
    labkit.heading("SRE: verifier health and reward gap (simulated)")
    rows = []
    for label, err, train, ev in (("healthy", 0.004, 0.62, 0.60), ("verifier flaky", 0.03, 0.64, 0.60),
                                  ("reward hacking", 0.004, 0.85, 0.61)):
        valid = 1 - err
        gap = impl.reward_gap(train, ev)
        verdict = "ok"
        if valid < 0.995:
            verdict = "pause: verifier errors"
        elif gap > 0.10:
            verdict = "review: reward gap"
        rows.append([label, labkit.pct(valid), round(gap, 3), verdict])
    labkit.table(rows, ["run", "valid verifier results", "reward gap", "decision"])


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
