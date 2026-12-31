"""Lesson 91 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""


def label_quality(records):
    """TODO 1: Fraction of feedback records whose label agrees with the reviewer.

    records is a list of dicts with keys label and reviewed (both strings).
    Ignore records where reviewed is None. Return 1.0 if nothing was reviewed.
    """
    raise NotImplementedError("TODO 1: implement label_quality in exercises.py")


def poison_filter(records, max_per_source):
    """TODO 2: Drop feedback from sources that submit too much.

    records is a list of dicts with key source. Keep records in order, but once
    a source has contributed max_per_source records, drop its later records.
    Return (kept, dropped_counts) where dropped_counts maps source -> dropped.
    """
    raise NotImplementedError("TODO 2: implement poison_filter in exercises.py")


def should_retrain(new_labels, drift, min_labels, drift_threshold):
    """TODO 3: Trigger retraining when enough new labels exist or drift is high.

    Return True if new_labels >= min_labels or drift >= drift_threshold.
    """
    raise NotImplementedError("TODO 3: implement should_retrain in exercises.py")


def promote(candidate_score, champion_score, min_gain, slices_ok):
    """TODO 4: Promote a retrained model only if it beats the champion and no slice regresses.

    Return "promote" if candidate_score >= champion_score + min_gain and slices_ok
    is True, otherwise "keep-champion".
    """
    raise NotImplementedError("TODO 4: implement promote in exercises.py")
