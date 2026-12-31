"""Reference solution for the Lesson 28 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


import math


def desired_replicas(queued_tokens, target_tokens_per_replica, min_replicas=1, max_replicas=20):
    want = math.ceil(queued_tokens / target_tokens_per_replica) if queued_tokens > 0 else 0
    return max(min_replicas, min(max_replicas, want))


import math


def simulate_autoscaler(demand, per_replica_capacity, cold_start_steps, count_pending, scale_down_delay=3, initial=1):
    ready = initial
    pending = []
    below = 0
    ready_series, total_series = [], []
    misses = events = 0
    for d in demand:
        pending = [p - 1 for p in pending]
        arrived = sum(1 for p in pending if p <= 0)
        pending = [p for p in pending if p > 0]
        ready += arrived
        counted = ready + len(pending) if count_pending else ready
        if counted == 0:
            desired = math.ceil(d / per_replica_capacity)
        else:
            desired = math.ceil(counted * d / (per_replica_capacity * counted))
        total = ready + len(pending)
        # A controller that ignores pending replicas compares desired with ready only,
        # so it requests the same new replicas again on every step while they start.
        basis = total if count_pending else ready
        if desired > basis:
            pending += [cold_start_steps] * (desired - basis)
            events += 1
            below = 0
        elif desired < ready:
            below += 1
            if below >= scale_down_delay:
                ready -= 1
                below = 0
                events += 1
        else:
            below = 0
        if d > per_replica_capacity * ready:
            misses += 1
        ready_series.append(ready)
        total_series.append(ready + len(pending))
    return {"ready": ready_series, "replicas_series": total_series, "slo_miss_steps": misses, "scale_events": events}


def scale_to_zero(requests_per_step, idle_steps_before_zero, cold_start_steps, warm_pool):
    ready = 1
    idle = 0
    starting = None
    cold = gpu_steps = zero = 0
    for req in requests_per_step:
        if starting is not None:
            starting -= 1
            if starting <= 0:
                ready = max(ready, 1)
                starting = None
        if req == 0:
            idle += 1
            if idle >= idle_steps_before_zero and starting is None:
                ready = warm_pool
        else:
            idle = 0
            if ready == 0:
                cold += req
                if starting is None:
                    starting = cold_start_steps
        gpu_steps += ready
        if ready == 0:
            zero += 1
    return {"cold_delayed": cold, "gpu_steps": gpu_steps, "zero_steps": zero}
