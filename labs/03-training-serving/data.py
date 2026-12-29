import argparse
import hashlib
import json
import random
from pathlib import Path

STATE = Path(".state")
TEACHER = "Qwen/Qwen2.5-1.5B-Instruct"
STUDENT = "Qwen/Qwen2.5-0.5B-Instruct"
REVISIONS = {
    TEACHER: "989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
    STUDENT: "7ae557604adf67be50417f59c2c2f167def9a775",
}

TENANTS = ("tenant-a", "tenant-b")
SEVERITIES = ("low", "medium", "high", "critical")

SCHEMA = (
    "events(event_id TEXT, tenant TEXT, host TEXT, severity TEXT, failed_logins INTEGER, malware_confirmed INTEGER)"
)


def target_sql(alert):
    """The reference query: only this tenant's events for this host."""
    return (
        "SELECT event_id FROM events "
        f"WHERE tenant = '{alert['tenant']}' AND host = '{alert['host']}' "
        "ORDER BY event_id"
    )


def prompt(alert):
    return (
        "You are a SOC investigation assistant. Write one SQLite SELECT statement that returns the "
        "event_id of every event for this alert's tenant and host. Never return another tenant's events.\n"
        f"Schema: {SCHEMA}\n"
        "Return only the SQL statement.\n"
        "Alert: " + json.dumps(alert, separators=(",", ":"), sort_keys=True)
    )


def build_events(alerts):
    """Synthetic events table shared by the verifier.

    Every alert host has events for its own tenant and for the other tenant, so a
    query that forgets the tenant filter returns rows it should not.
    """
    rng = random.Random(1234)
    events = []
    n = 0
    for alert in alerts:
        other = "tenant-b" if alert["tenant"] == "tenant-a" else "tenant-a"
        for tenant, count in ((alert["tenant"], 2 + rng.randint(0, 2)), (other, 1 + rng.randint(0, 1))):
            for _ in range(count):
                n += 1
                events.append({
                    "event_id": f"evt-{n:05d}",
                    "tenant": tenant,
                    "host": alert["host"],
                    "severity": rng.choice(SEVERITIES),
                    "failed_logins": rng.randint(0, 20),
                    "malware_confirmed": rng.randint(0, 1),
                })
    return events


def create(split, count, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(count):
        alert = {
            "tenant": TENANTS[i % 2],
            "host": f"{split}-host-{i:04d}",
            "severity": rng.choice(SEVERITIES),
        }
        rows.append({
            "id": f"{split}-{i:04d}",
            "split": split,
            "alert": alert,
            "prompt": prompt(alert),
        })
    rng.shuffle(rows)
    return rows


def all_alerts():
    alerts = []
    for split, count, seed in SPLITS:
        alerts += [r["alert"] for r in create(split, count, seed)]
    return alerts


SPLITS = [("train", 300, 11), ("rl", 150, 22), ("test", 60, 33)]


def expected_for(alert, events):
    ids = sorted(e["event_id"] for e in events if e["tenant"] == alert["tenant"] and e["host"] == alert["host"])
    return {"tenant": alert["tenant"], "host": alert["host"], "event_ids": ids}


def read_rows(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]


def write_rows(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def implementation():
    import importlib
    import os
    return importlib.import_module("reference_solution" if os.environ.get("LAB_REFERENCE") == "1" else "exercises")


def load_events():
    return read_rows(STATE / "events.jsonl")


if __name__ == "__main__":
    argparse.ArgumentParser().parse_args()
    events = build_events(all_alerts())
    write_rows(STATE / "events.jsonl", events)
    print(f"{STATE / 'events.jsonl'}: {len(events)} synthetic events sha256={file_hash(STATE / 'events.jsonl')[:12]}")
    for split, count, seed in SPLITS:
        rows = create(split, count, seed)
        for r in rows:
            r["expected"] = expected_for(r["alert"], events)
            r["target"] = target_sql(r["alert"])
        path = STATE / f"{split}.jsonl"
        write_rows(path, rows)
        hosts = len({r["alert"]["host"] for r in rows})
        print(f"{path}: {count} rows, {hosts} hosts sha256={file_hash(path)[:12]}")
