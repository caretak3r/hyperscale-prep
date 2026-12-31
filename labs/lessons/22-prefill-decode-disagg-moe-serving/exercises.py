"""Lesson 22 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def size_pools(rps, prefill_tokens, output_tokens, prefill_tps_per_gpu, decode_tps_per_gpu, headroom=0.3):
    """TODO 1: GPUs needed for prefill and decode pools."""
    raise NotImplementedError("TODO 1: implement size_pools in exercises.py")


def kv_transfer_ms(prompt_tokens, kv_bytes_per_token, bandwidth_gbps, overhead_ms=2.0):
    """TODO 2: KV transfer latency in ms."""
    raise NotImplementedError("TODO 2: implement kv_transfer_ms in exercises.py")


def expert_balance(tokens_per_expert):
    """TODO 3: expert load imbalance and hot experts."""
    raise NotImplementedError("TODO 3: implement expert_balance in exercises.py")
