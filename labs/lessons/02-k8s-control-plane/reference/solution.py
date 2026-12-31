"""Reference solution for the Lesson 2 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def classify_request(req):
    verb = req["verb"].upper()
    if verb in ("POST", "PUT", "PATCH", "DELETE"):
        return "mutating"
    if verb == "LIST" and req.get("scope") == "cluster":
        return "list_cluster"
    if verb == "LIST" and req.get("scope") == "namespace":
        return "list_namespace"
    return "read"


def apf_admit(level, state, levels):
    cfg = levels[level]
    cur = state.get(level, {"executing": 0, "queued": 0})
    if cur["executing"] < cfg["concurrency"]:
        return "executing"
    if cur["queued"] < cfg["queue_limit"]:
        return "queued"
    return "rejected"


def etcd_health(stats):
    problems = []
    if stats["wal_fsync_p99_ms"] > 10:
        problems.append("wal_fsync_slow")
    if stats["leader_changes_1h"] > 0:
        problems.append("leader_changes")
    if stats["db_bytes"] / stats["quota_bytes"] > 0.8:
        problems.append("quota_high")
    if not stats["has_leader"]:
        problems.append("no_leader")
    return problems
