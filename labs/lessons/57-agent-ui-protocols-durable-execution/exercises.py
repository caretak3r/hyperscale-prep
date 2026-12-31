"""Lesson 57 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def stream_lifetime(events, duration_s, request_timeout_s=None, idle_timeout_s=None, heartbeat_s=None, buffering=False):
    """TODO 1: SSE stream lifetime through proxies."""
    raise NotImplementedError("TODO 1: implement stream_lifetime in exercises.py")


def resume_run(steps, crashes, checkpoint_every, durable=True):
    """TODO 2: durable resume from checkpoints."""
    raise NotImplementedError("TODO 2: implement resume_run in exercises.py")


def connection_limit(tabs, protocol, multiplex=False):
    """TODO 3: connection limits for agent streams."""
    raise NotImplementedError("TODO 3: implement connection_limit in exercises.py")
