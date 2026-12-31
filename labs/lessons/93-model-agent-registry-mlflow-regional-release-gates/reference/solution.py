"""Reference solution for the Lesson 93 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""
import hashlib
import json


def bundle_digest(parts):
    body = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(body).hexdigest()


def gate(candidate, champion, segments, max_regression):
    for s in segments:
        if s not in candidate or s not in champion:
            return "block"
        if candidate[s] < champion[s] - max_regression:
            return "block"
    return "promote"


def resolve_alias(aliases, name):
    if name not in aliases:
        raise KeyError(name)
    return aliases[name]


def rollback_target(history, bad_digest, quarantined):
    if bad_digest not in history:
        idx = len(history)
    else:
        idx = len(history) - 1 - history[::-1].index(bad_digest)
    for d in reversed(history[:idx]):
        if d != bad_digest and d not in quarantined:
            return d
    return None
