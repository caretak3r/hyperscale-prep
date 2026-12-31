"""Lesson 87 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""
import struct


def f32(x):
    """Round a Python float to IEEE-754 single precision, like a GPU accumulator."""
    return struct.unpack("f", struct.pack("f", x))[0]


def reduce_split(values, splits):
    """TODO 1: Sum values in splits contiguous chunks, then sum the chunk sums.

    This imitates a kernel whose reduction order depends on the batch shape.
    Add the elements of each chunk left to right in float32, using f32() after every addition, then add the chunk sums the same way. Chunks should be as equal as
    possible; the first len(values) % splits chunks get one extra element.
    Raise ValueError if splits < 1.
    """
    raise NotImplementedError("TODO 1: implement reduce_split in exercises.py")


def invariant_reduce(values):
    """TODO 2: A batch-invariant reduction: always sum in the same fixed order.

    Use splits=4 regardless of batch size, via reduce_split.
    """
    raise NotImplementedError("TODO 2: implement invariant_reduce in exercises.py")


def drift_detected(golden, candidate, tolerance):
    """TODO 3: True if any position differs by more than tolerance.

    golden and candidate are lists of floats of equal length.
    Raise ValueError if lengths differ.
    """
    raise NotImplementedError("TODO 3: implement drift_detected in exercises.py")


def quarantine_decision(history, recurrences, max_quarantines, current_quarantines):
    """TODO 4: Decide whether to quarantine a node after probe results.

    history is a list of recent probe results for one node, each "ok" or "bad",
    oldest first. Quarantine only if the last recurrences results are all "bad".
    If quarantining would make current_quarantines + 1 > max_quarantines, return
    "hold" instead (never let a bad probe drain the fleet).
    Otherwise return "quarantine" or "keep".
    """
    raise NotImplementedError("TODO 4: implement quarantine_decision in exercises.py")
