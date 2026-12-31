"""Reference solution for the Lesson 44 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def watch_fanout(watchers, objects, object_kb, changes_per_min):
    return {"events_per_min": watchers * changes_per_min, "relist_mb": watchers * objects * object_kb / 1024,
            "events_per_change": watchers}


def apf_simulate(requests, levels, total_concurrency):
    stats = {l: {"executed": 0, "queued": 0, "rejected": 0} for l in levels}
    executing = []  # [level, cost, age]
    queues = {l: [] for l in levels}

    def fits(level, cost):
        level_used = sum(c for l, c, _ in executing if l == level)
        total_used = sum(c for _, c, _ in executing)
        return level_used + cost <= levels[level]["share"] * total_concurrency and total_used + cost <= total_concurrency

    def drain():
        progress = True
        while progress:
            progress = False
            for l in queues:
                if queues[l] and fits(l, queues[l][0]):
                    executing.append([l, queues[l].pop(0), 0])
                    stats[l]["executed"] += 1
                    progress = True

    for req in requests:
        for e in executing:
            e[2] += 1
        executing = [e for e in executing if e[2] < 40]
        drain()
        l, cost = req["level"], req["cost"]
        if not queues[l] and fits(l, cost):
            executing.append([l, cost, 0])
            stats[l]["executed"] += 1
        elif len(queues[l]) < levels[l]["queue_limit"]:
            queues[l].append(cost)
            stats[l]["queued"] += 1
        else:
            stats[l]["rejected"] += 1
    return stats


def etcd_capacity(resources, quota_gb=8):
    sizes = {r["name"]: r["count"] * r["avg_kb"] / 1024 / 1024 for r in resources}
    used = sum(sizes.values())
    return {"used_gb": used, "utilization": used / quota_gb, "alarm": used > quota_gb, "top": max(sizes, key=sizes.get) if sizes else None}
