"""Reference solution for the Lesson 83 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""


def attention_flops(seq_len, layers, d_model):
    if seq_len <= 0:
        raise ValueError("seq_len must be positive")
    return 2 * seq_len ** 2 * d_model * layers


def route_by_length(prompt_tokens, threshold=32768):
    return "interactive" if prompt_tokens <= threshold else "long-prefill"


def chunk_schedule(prompt_tokens, chunk_size):
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    chunks = []
    left = prompt_tokens
    while left > 0:
        c = min(chunk_size, left)
        chunks.append(c)
        left -= c
    return chunks


def admit_by_kv(active_kv_tokens, new_request_kv_tokens, kv_capacity_tokens, headroom=0.1):
    return active_kv_tokens + new_request_kv_tokens <= kv_capacity_tokens * (1 - headroom)


def ulysses_ok(num_kv_heads, sp_degree):
    return sp_degree > 0 and num_kv_heads % sp_degree == 0
