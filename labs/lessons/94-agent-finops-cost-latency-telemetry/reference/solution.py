"""Reference solution for the Lesson 94 lab."""


def dedupe(events):
    seen = {}
    for event in events:
        key = event["event_id"]
        if key in seen:
            if seen[key] != event:
                raise ValueError(f"conflicting usage event: {key}")
            continue
        seen[key] = event
    return list(seen.values())


def allocate(total_cents, idle_cents, events):
    if total_cents < 0 or idle_cents < 0 or idle_cents > total_cents:
        raise ValueError("invalid cost or idle amount")
    weights = {}
    for e in events:
        if e["kind"] != "inference":
            continue
        inp, cached, out = e["input_tokens"], e["cache_read_tokens"], e["output_tokens"]
        if min(inp, cached, out) < 0 or cached > inp:
            raise ValueError("invalid token counts")
        w = 10 * (inp - cached) + cached + 40 * out
        if w > 0:
            weights[e["tenant"]] = weights.get(e["tenant"], 0) + w
    total_weight = sum(weights.values())
    if total_weight == 0:
        return {"__idle__": total_cents}
    active = total_cents - idle_cents
    result = {}
    remainders = {}
    for tenant, w in weights.items():
        result[tenant], remainders[tenant] = divmod(active * w, total_weight)
    left = active - sum(result.values())
    for tenant in sorted(weights, key=lambda t: (-remainders[t], t))[:left]:
        result[tenant] += 1
    result["__idle__"] = idle_cents
    return result


def training_cost(intervals, storage_cents):
    if storage_cents < 0:
        raise ValueError("negative storage cost")
    total = 0
    for i in intervals:
        if min(i["gpus"], i["hours"], i["cents_per_gpu_hour"]) < 0:
            raise ValueError("negative training usage")
        total += i["gpus"] * i["hours"] * i["cents_per_gpu_hour"]
    return round(total + storage_cents)


def cost_per_resolved(case_costs, resolved_cases):
    n = len(set(resolved_cases))
    if n == 0:
        return None
    return sum(case_costs.values()) / n


def tenant_view(authenticated_tenant, requested_tenant, allocation):
    if (not authenticated_tenant or authenticated_tenant != requested_tenant
            or authenticated_tenant.startswith("__")):
        raise PermissionError("tenant cannot read this allocation")
    return {"tenant": authenticated_tenant, "cents": allocation.get(authenticated_tenant, 0)}
