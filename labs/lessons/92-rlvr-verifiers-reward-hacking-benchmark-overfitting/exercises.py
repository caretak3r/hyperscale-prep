"""Lesson 92 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""


def grade(result):
    """TODO 1: Turn a verifier result into a reward and a status.

    result is a dict with key status, one of "pass", "fail", "error".
    Return (reward, status):
      pass -> (1.0, "pass"), fail -> (0.0, "fail"), error -> (None, "error")
    Verifier errors must not be scored as failures. Raise ValueError for any
    other status.
    """
    raise NotImplementedError("TODO 1: implement grade in exercises.py")


def hack_detected(output, expected, used_forbidden):
    """TODO 2: Detect reward hacking.

    Return True if the output equals expected but used_forbidden is True
    (the answer is right only because the solution read hidden tests or
    hard-coded outputs), otherwise False.
    """
    raise NotImplementedError("TODO 2: implement hack_detected in exercises.py")


def reward_gap(train_reward, eval_score):
    """TODO 3: Gap between training reward and held-out evaluation score."""
    raise NotImplementedError("TODO 3: implement reward_gap in exercises.py")


def importance_weight(train_logprob, rollout_logprob, clip):
    """TODO 4: Clipped importance weight for trainer/rollout mismatch.

    weight = exp(train_logprob - rollout_logprob), clipped to [1/clip, clip].
    Raise ValueError if clip <= 1.
    """
    raise NotImplementedError("TODO 4: implement importance_weight in exercises.py")
