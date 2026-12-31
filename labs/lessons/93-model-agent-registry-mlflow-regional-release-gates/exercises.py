"""Lesson 93 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""


def bundle_digest(parts):
    """TODO 1: Content digest of an agent bundle.

    parts maps component name -> content string (weights, prompt, tools, config).
    Return the sha256 hex digest of a canonical JSON encoding: json.dumps with
    sort_keys=True and separators=(",", ":"). Changing any component must change
    the digest.
    """
    raise NotImplementedError("TODO 1: implement bundle_digest in exercises.py")


def gate(candidate, champion, segments, max_regression):
    """TODO 2: Regional release gate.

    candidate and champion map segment name -> score. segments is the list of
    required segments. Return "block" if any required segment is missing from
    either dict, or if candidate[s] < champion[s] - max_regression for any
    required segment. Otherwise return "promote".
    """
    raise NotImplementedError("TODO 2: implement gate in exercises.py")


def resolve_alias(aliases, name):
    """TODO 3: Resolve an alias to a digest once, at release time.

    aliases maps alias -> digest. Return the digest, or raise KeyError if the
    alias is unknown. Callers deploy the returned digest, not the alias.
    """
    raise NotImplementedError("TODO 3: implement resolve_alias in exercises.py")


def rollback_target(history, bad_digest, quarantined):
    """TODO 4: Pick the rollback target.

    history is a list of digests in deployment order, oldest first.
    Return the most recent digest before the last occurrence of bad_digest that
    is not in quarantined and is not bad_digest. Return None if there is none.
    """
    raise NotImplementedError("TODO 4: implement rollback_target in exercises.py")
