"""Reference solution for the Lesson 77 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def admit_media(item, policy):
    reasons = []
    if "host" in item and item["host"] not in policy.get("allowed_hosts", []):
        reasons.append("host_not_allowed")
    if item.get("redirects", 0) > policy.get("max_redirects", 0):
        reasons.append("redirect")
    if item.get("bytes", 0) > policy.get("max_bytes", float("inf")):
        reasons.append("bytes")
    if item.get("width", 0) * item.get("height", 0) > policy.get("max_pixels", float("inf")):
        reasons.append("pixels")
    if item.get("items", 1) > policy.get("max_items", float("inf")):
        reasons.append("too_many_items")
    return {"admitted": not reasons, "reasons": sorted(reasons)}


def encoder_cache(requests, capacity, isolate_tenants=True, encode_ms=40.0):
    order = []
    owner = {}
    hits = misses = cross = evictions = 0
    encoder_ms = 0.0
    for tenant, digest in requests:
        key = (tenant, digest) if isolate_tenants else digest
        if key in order:
            hits += 1
            if owner.get(key) != tenant:
                cross += 1
            order.remove(key)
        else:
            misses += 1
            encoder_ms += encode_ms
        order.append(key)
        owner[key] = tenant
        if len(order) > capacity:
            old = order.pop(0)
            owner.pop(old, None)
            evictions += 1
    return {"hits": hits, "misses": misses, "cross_tenant_hits": cross, "evictions": evictions, "encoder_ms": encoder_ms}


def epd_capacity(requests_per_s, images_per_request, encoder_images_per_s, prefill_tokens_per_s, tokens_per_image, text_tokens, decode_tokens_per_s, output_tokens):
    import math
    encoder = math.ceil(requests_per_s * images_per_request / encoder_images_per_s) if images_per_request else 0
    prefill = math.ceil(requests_per_s * (images_per_request * tokens_per_image + text_tokens) / prefill_tokens_per_s)
    decode = math.ceil(requests_per_s * output_tokens / decode_tokens_per_s)
    return {"encoder": encoder, "prefill": prefill, "decode": decode, "total": encoder + prefill + decode}
