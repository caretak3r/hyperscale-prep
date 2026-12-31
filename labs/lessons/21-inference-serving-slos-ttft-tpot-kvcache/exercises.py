"""Lesson 21 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def request_metrics(requests, ttft_slo_ms=1000, tpot_slo_ms=50):
    """TODO 1: TTFT and TPOT percentiles and goodput under both SLOs."""
    raise NotImplementedError("TODO 1: implement request_metrics in exercises.py")


def kv_admit(waiting, running, kv_capacity, max_seqs):
    """TODO 2: admit requests in order while KV cache and sequence slots allow."""
    raise NotImplementedError("TODO 2: implement kv_admit in exercises.py")


def decode_step_ms(batch_size, base_ms=8.0, per_seq_ms=0.6):
    """TODO 3: approximate decode step time for a batch."""
    raise NotImplementedError("TODO 3: implement decode_step_ms in exercises.py")
