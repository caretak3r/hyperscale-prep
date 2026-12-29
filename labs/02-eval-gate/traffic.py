import argparse
import collections
import json
import urllib.error
import urllib.request


def collect(url, count):
    versions = collections.Counter()
    statuses = collections.Counter()
    for _ in range(count):
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                status = r.status
                body = json.load(r)
        except urllib.error.HTTPError as e:
            status = e.code
            try:
                body = json.load(e)
            except Exception:
                body = {}
        except Exception:
            statuses["connection_error"] += 1
            continue
        versions[body.get("version", "unknown")] += 1
        statuses[str(status)] += 1
    return {"versions": dict(versions), "statuses": dict(statuses)}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://127.0.0.1:8080/triage")
    p.add_argument("--count", type=int, default=100)
    a = p.parse_args()
    print(json.dumps(collect(a.url, a.count)))
