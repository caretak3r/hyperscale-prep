"""Lesson 83 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""


def attention_flops(seq_len, layers, d_model):
    """TODO 1: Approximate causal attention FLOPs for one prefill.

    Use 2 * seq_len^2 * d_model * layers (the quadratic term, ignoring the 1/2
    causal factor). Raise ValueError if seq_len <= 0.
    """
    raise NotImplementedError("TODO 1: implement attention_flops in exercises.py")


def route_by_length(prompt_tokens, threshold=32768):
    """TODO 2: Length-stratified routing.

    Return "interactive" if prompt_tokens <= threshold, else "long-prefill".
    """
    raise NotImplementedError("TODO 2: implement route_by_length in exercises.py")


def chunk_schedule(prompt_tokens, chunk_size):
    """TODO 3: Split a prefill into chunks.

    Return a list of chunk lengths, each at most chunk_size, summing to
    prompt_tokens. Example: chunk_schedule(2500, 1000) == [1000, 1000, 500].
    Raise ValueError if chunk_size <= 0.
    """
    raise NotImplementedError("TODO 3: implement chunk_schedule in exercises.py")


def admit_by_kv(active_kv_tokens, new_request_kv_tokens, kv_capacity_tokens, headroom=0.1):
    """TODO 4: KV-aware admission for reasoning requests.

    Admit (return True) only if active_kv_tokens + new_request_kv_tokens
    <= kv_capacity_tokens * (1 - headroom). This reserves headroom so running
    reasoning sessions can keep growing without preemption.
    """
    raise NotImplementedError("TODO 4: implement admit_by_kv in exercises.py")


def ulysses_ok(num_kv_heads, sp_degree):
    """TODO 5: Ulysses sequence parallelism needs num_kv_heads % sp_degree == 0."""
    raise NotImplementedError("TODO 5: implement ulysses_ok in exercises.py")
