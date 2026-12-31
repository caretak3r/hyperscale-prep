"""Lesson 32 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def cohen_kappa(a, b):
    """TODO 1: Cohen's kappa between two raters."""
    raise NotImplementedError("TODO 1: implement cohen_kappa in exercises.py")


def consistency(offline, online, tolerance=0.03):
    """TODO 2: offline versus online score comparison per release."""
    raise NotImplementedError("TODO 2: implement consistency in exercises.py")


def cache_lookup(cache, request, required=("prompt_digest", "candidate", "judge_digest", "rubric")):
    """TODO 3: judge cache lookup that refuses incomplete keys."""
    raise NotImplementedError("TODO 3: implement cache_lookup in exercises.py")
