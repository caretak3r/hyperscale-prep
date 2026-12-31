"""Reference solution for the Lesson 87 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""
import struct


def f32(x):
    """Round a Python float to IEEE-754 single precision, like a GPU accumulator."""
    return struct.unpack("f", struct.pack("f", x))[0]


def reduce_split(values, splits):
    if splits < 1:
        raise ValueError("splits must be >= 1")
    n = len(values)
    splits = min(splits, n) if n else 1
    base, extra = divmod(n, splits)
    out = []
    i = 0
    for s in range(splits):
        size = base + (1 if s < extra else 0)
        acc = 0.0
        for v in values[i:i + size]:
            acc = f32(acc + v)
        out.append(acc)
        i += size
    acc = 0.0
    for v in out:
        acc = f32(acc + v)
    return acc


def invariant_reduce(values):
    return reduce_split(values, 4)


def drift_detected(golden, candidate, tolerance):
    if len(golden) != len(candidate):
        raise ValueError("length mismatch")
    return any(abs(a - b) > tolerance for a, b in zip(golden, candidate))


def quarantine_decision(history, recurrences, max_quarantines, current_quarantines):
    if recurrences < 1 or len(history) < recurrences:
        return "keep"
    if all(h == "bad" for h in history[-recurrences:]):
        if current_quarantines + 1 > max_quarantines:
            return "hold"
        return "quarantine"
    return "keep"
