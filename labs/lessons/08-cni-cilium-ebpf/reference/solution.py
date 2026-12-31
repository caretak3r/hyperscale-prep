"""Reference solution for the Lesson 8 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def identity_for(pods):
    ids, out, nxt = {}, {}, 1000
    for p in pods:
        key = tuple(sorted((k, v) for k, v in p["labels"].items() if not k.startswith("ignore_")))
        if key not in ids:
            ids[key] = nxt
            nxt += 1
        out[p["name"]] = ids[key]
    return out


def _matches(selector, labels):
    return all(labels.get(k) == v for k, v in selector.items())


def policy_verdict(flow, policies):
    selecting = [p for p in policies if _matches(p["endpoint"], flow["dst_labels"])]
    if not selecting:
        return "FORWARDED"
    for p in selecting:
        if _matches(p["from"], flow["src_labels"]) and flow["port"] in p["ports"]:
            return "FORWARDED"
    return "DROPPED"


def ipam_allocate(pool_size, events):
    held, failed = set(), []
    for op, pod in events:
        if op == "add":
            if pod in held:
                continue
            if len(held) < pool_size:
                held.add(pod)
            else:
                failed.append(pod)
        elif op == "del":
            held.discard(pod)
    return {"allocated": sorted(held), "failed": failed, "free": pool_size - len(held)}
