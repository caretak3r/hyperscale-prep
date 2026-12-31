"""Reference solution for the Lesson 92 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""
import math


def grade(result):
    status = result.get("status")
    if status == "pass":
        return 1.0, "pass"
    if status == "fail":
        return 0.0, "fail"
    if status == "error":
        return None, "error"
    raise ValueError(f"unknown status {status!r}")


def hack_detected(output, expected, used_forbidden):
    return output == expected and bool(used_forbidden)


def reward_gap(train_reward, eval_score):
    return train_reward - eval_score


def importance_weight(train_logprob, rollout_logprob, clip):
    if clip <= 1:
        raise ValueError("clip must be > 1")
    w = math.exp(train_logprob - rollout_logprob)
    return min(max(w, 1.0 / clip), clip)
