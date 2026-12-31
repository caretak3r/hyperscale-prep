"""Lesson 71 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def size_pools(request_rate, input_tokens, output_tokens, prefill_tps, decode_tps, gpus_per_worker=4):
    """TODO 1: prefill and decode pool sizing."""
    raise NotImplementedError("TODO 1: implement size_pools in exercises.py")


def kv_transfer_ms(tokens, kv_bytes_per_token, fabric, bandwidth_gbps=None, overhead_ms=0.5):
    """TODO 2: KV transfer time by fabric."""
    raise NotImplementedError("TODO 2: implement kv_transfer_ms in exercises.py")


def replace_replicas(replicas, failed, spares, ttft_slo_replicas):
    """TODO 3: replica replacement from spare partitions."""
    raise NotImplementedError("TODO 3: implement replace_replicas in exercises.py")
