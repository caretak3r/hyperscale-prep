"""Lesson 9 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def np_verdict(flow, policies, pods):
    """TODO 1: ALLOW or DENY after checking ingress at the destination and egress at the source."""
    raise NotImplementedError("TODO 1: implement np_verdict in exercises.py")


def rdma_bypass(flow, policies, pods):
    """TODO 2: True if a net1 flow would be denied on eth0."""
    raise NotImplementedError("TODO 2: implement rdma_bypass in exercises.py")


def sflow_rate(link_gbps, target_samples_per_sec, avg_packet_bytes=800):
    """TODO 3: smallest 1-in-N sampling rate that stays within the collector's target."""
    raise NotImplementedError("TODO 3: implement sflow_rate in exercises.py")
