"""Lesson 73 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def accuracy_gate(base_score, candidate_score, max_drop=0.01, signed=True):
    """TODO 1: accuracy and signature gate for quantized artifacts."""
    raise NotImplementedError("TODO 1: implement accuracy_gate in exercises.py")


def spec_decode(draft_len, accept_prob, draft_cost=0.2, steps=1000, seed=0):
    """TODO 2: speculative decoding simulation."""
    raise NotImplementedError("TODO 2: implement spec_decode in exercises.py")


def choose_draft_len(accept_prob, candidates=(1, 2, 3, 4, 6, 8), draft_cost=0.2):
    """TODO 3: pick draft length by simulated speedup."""
    raise NotImplementedError("TODO 3: implement choose_draft_len in exercises.py")
