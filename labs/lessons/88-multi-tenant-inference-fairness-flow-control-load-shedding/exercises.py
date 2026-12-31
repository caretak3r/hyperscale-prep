"""Lesson 88 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""


def deficit_pick(queues, deficits, quantum):
    """TODO 1: One round of deficit round robin.

    queues maps tenant -> list of request costs (tokens), front of the queue first.
    deficits maps tenant -> current deficit counter.
    Visit tenants in sorted order. For each tenant with a non-empty queue, add
    quantum to its deficit, then serve requests from the front while the front
    request's cost is <= the tenant's deficit, subtracting each served cost.
    A tenant with an empty queue has its deficit reset to 0.
    Return the list of (tenant, cost) served this round, in service order.
    Mutate queues and deficits in place.
    """
    raise NotImplementedError("TODO 1: implement deficit_pick in exercises.py")


def admit(queue_tokens, tenant_tokens, tenant_limit, global_limit):
    """TODO 2: Admission control.

    Return "reject-tenant" if tenant_tokens + the new request would exceed
    tenant_limit, "shed" if queue_tokens is already above global_limit,
    otherwise "admit". queue_tokens is the queued work before this request;
    tenant_tokens is the tenant's queued work including this request.
    Check the tenant limit first.
    """
    raise NotImplementedError("TODO 2: implement admit in exercises.py")


def shed_order(requests):
    """TODO 3: Order requests for load shedding, first to shed first.

    requests is a list of dicts with keys id, priority (lower number = more
    important) and age_s. Shed lowest priority first; within a priority, shed
    the youngest first so requests that already waited are kept.
    Return the list of ids.
    """
    raise NotImplementedError("TODO 3: implement shed_order in exercises.py")


def fairness_index(throughputs):
    """TODO 4: Jain's fairness index: (sum x)^2 / (n * sum x^2).

    throughputs is a list of per-tenant throughput values. Return 1.0 for an
    empty list or if every value is 0.
    """
    raise NotImplementedError("TODO 4: implement fairness_index in exercises.py")
