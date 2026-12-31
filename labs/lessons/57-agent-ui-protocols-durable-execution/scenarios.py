"""Scenarios for the Lesson 57 lab: SSE streams, durable resume and connection limits."""
import labkit


def baseline(impl):
    """Healthy stream."""
    labkit.heading("Baseline: 40 s run, events every 2 s, proxy buffering off, timeouts generous")
    ev = list(range(2, 40, 2))
    r = impl.stream_lifetime(ev, 40, request_timeout_s=None, idle_timeout_s=60, heartbeat_s=15)
    print("ended at %s s, completed=%s, reason=%s, events delivered %d, max delivery delay %.0f s" % (
        r["ended_at"], r["completed"], r["reason"], len(r["delivered"]), r["max_delivery_delay_s"]))


def drill(impl):
    """Break it: buffering, route timeout, idle timeout, connection limit, worker loss."""
    labkit.heading("Drill A: stream configurations")
    steady = list(range(2, 40, 2))
    long_run = list(range(2, 90, 2))
    thinking = [2, 4, 6] + list(range(100, 130, 2))
    cases = [("proxy buffering on", steady, 40, dict(buffering=True)),
             ("Envoy default route timeout 15 s, 90 s run", long_run, 90, dict(request_timeout_s=15)),
             ("model thinks for 94 s, idle timeout 60 s", thinking, 130, dict(idle_timeout_s=60)),
             ("same, heartbeat every 15 s", thinking, 130, dict(idle_timeout_s=60, heartbeat_s=15))]
    rows = []
    for label, ev, dur, kw in cases:
        r = impl.stream_lifetime(ev, dur, **kw)
        rows.append([label, "%s s" % r["ended_at"], r["reason"], len(r["delivered"]), "%.0f s" % r["max_delivery_delay_s"]])
    labkit.table(rows, ["case", "ended at", "reason", "events delivered", "max delivery delay"])

    labkit.heading("Drill B: worker lost during a 100-step run")
    rows = []
    for label, durable, every in [("not durable", False, 10), ("durable, checkpoint every 10 steps", True, 10),
                                  ("durable, checkpoint every 25 steps", True, 25)]:
        r = impl.resume_run(100, [37, 80], every, durable=durable)
        rows.append([label, r["crashes"], r["reexecuted"], r["attempts"]])
    labkit.table(rows, ["configuration", "worker losses", "steps re-executed", "attempts"])

    labkit.heading("Drill C: several agent tabs in one browser")
    rows = []
    for label, proto, mux in [("HTTP/1.1", "h1", False), ("HTTP/2", "h2", False), ("HTTP/1.1, multiplexed runs", "h1", True)]:
        r = impl.connection_limit(7, proto, mux)
        rows.append([label, r["opened"], r["blocked"], r["connections"]])
    labkit.table(rows, ["setup", "tabs opened", "tabs blocked", "connections"])


def security(impl):
    """Hardening: streams and durable state."""
    labkit.heading("Security: agent UI and durable runs")
    rows = [("stream auth", "token checked on connect and on resume", "ok"),
            ("resume", "Last-Event-ID replay scoped to the run owner", "ok"),
            ("resume", "event ids guessable across users", "REVIEW"),
            ("checkpoints", "encrypted, tenant scoped", "ok"),
            ("human approval", "approval bound to the exact action and arguments", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: stream and resume SLIs."""
    labkit.heading("SRE: SLIs from the lesson")
    print("stream connects: 9,970 of 10,000 succeeded (%s)" % labkit.pct(0.997))
    print("streams ending with a terminal run event: 9,850 of 9,970 (%s)" % labkit.pct(9850 / 9970))
    lat = [20, 25, 30, 35, 40, 55, 70, 90, 140, 300]
    print("event delivery latency p50 %d ms, p99 %d ms" % (labkit.percentile(lat, 50), labkit.percentile(lat, 99)))
    print("durable resume: 48 of 50 interrupted runs resumed (%s)" % labkit.pct(48 / 50))
    print("Example SLOs: 99.9% stream connects succeed; 99.5% of streams end with a terminal event; 99% durable resume.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
