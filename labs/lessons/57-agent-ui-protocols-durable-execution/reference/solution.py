"""Reference solution for the Lesson 57 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def stream_lifetime(events, duration_s, request_timeout_s=None, idle_timeout_s=None, heartbeat_s=None, buffering=False):
    points = sorted(set([0.0] + [float(e) for e in events if e <= duration_s] + [float(duration_s)]))
    if heartbeat_s:
        t = float(heartbeat_s)
        while t < duration_s:
            points.append(t)
            t += heartbeat_s
        points = sorted(set(points))
    last_byte = 0.0
    ended_at, reason = float(duration_s), "completed"
    for t in points[1:]:
        limits = []
        if request_timeout_s is not None and request_timeout_s < t:
            limits.append((float(request_timeout_s), "request timeout"))
        if idle_timeout_s is not None and last_byte + idle_timeout_s < t:
            limits.append((last_byte + idle_timeout_s, "idle timeout"))
        if limits:
            limits.sort(key=lambda x: (x[0], 0 if x[1] == "request timeout" else 1))
            ended_at, reason = limits[0]
            break
        last_byte = t
    delivered = [e for e in events if e <= ended_at and (reason == "completed" or e < ended_at or e <= ended_at)]
    delivered = [e for e in events if e <= ended_at]
    if buffering:
        delays = [ended_at - e for e in delivered]
    else:
        delays = [0.0 for _ in delivered]
    return {"ended_at": ended_at, "completed": reason == "completed", "reason": reason, "delivered": delivered,
            "max_delivery_delay_s": max(delays) if delays else 0.0}


def resume_run(steps, crashes, checkpoint_every, durable=True):
    reexecuted = 0
    for c in crashes:
        c = min(c, steps)
        if durable and checkpoint_every:
            resume_from = c - (c % checkpoint_every)
        else:
            resume_from = 0
        reexecuted += c - resume_from
    return {"completed": steps > 0, "reexecuted": reexecuted, "crashes": len(crashes), "lost_progress": reexecuted,
            "attempts": 1 + len(crashes)}


def connection_limit(tabs, protocol, multiplex=False):
    if protocol == "h2" or multiplex:
        return {"opened": tabs, "blocked": 0, "connections": 1 if tabs else 0}
    opened = min(tabs, 6)
    return {"opened": opened, "blocked": tabs - opened, "connections": opened}
