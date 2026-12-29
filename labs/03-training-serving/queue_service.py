import argparse
import json
import os
import sqlite3
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DB = os.environ.get("QUEUE_DB", ".state/queue.db")
VLLM = os.environ.get("VLLM_URL", "http://127.0.0.1:8000")


def connect():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def init():
    Path(DB).parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prompt TEXT NOT NULL,
            status TEXT NOT NULL,
            result TEXT,
            attempts INTEGER NOT NULL DEFAULT 0,
            created REAL NOT NULL
        )""")
        db.execute("UPDATE jobs SET status='queued' WHERE status='processing'")


def worker():
    while True:
        with connect() as db:
            job = db.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
            if job:
                db.execute("UPDATE jobs SET status='processing' WHERE id=?", (job["id"],))
        if not job:
            time.sleep(0.5)
            continue
        try:
            request = urllib.request.Request(
                VLLM + "/v1/chat/completions",
                data=json.dumps({
                    "model": os.environ.get("MODEL_NAME", "soc-model"),
                    "messages": [{"role": "user", "content": job["prompt"]}],
                    "temperature": 0, "max_tokens": 96,
                }).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=120) as response:
                result = json.load(response)["choices"][0]["message"]["content"]
            with connect() as db:
                db.execute("UPDATE jobs SET status='done', result=? WHERE id=?", (result, job["id"]))
            print(json.dumps({"event": "done", "id": job["id"]}), flush=True)
        except Exception as exc:
            with connect() as db:
                db.execute("UPDATE jobs SET status='queued', result=?, attempts=attempts+1 WHERE id=?",
                           (type(exc).__name__, job["id"]))
            print(json.dumps({"event": "retry", "id": job["id"], "error": type(exc).__name__}), flush=True)
            time.sleep(2)


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body):
        data = (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; version=0.0.4" if isinstance(body, str) else "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/healthz":
            return self.send(200, {"status": "ok"})
        if self.path == "/metrics":
            with connect() as db:
                depth = db.execute("SELECT count(*) FROM jobs WHERE status IN ('queued','processing')").fetchone()[0]
                done = db.execute("SELECT count(*) FROM jobs WHERE status='done'").fetchone()[0]
            return self.send(200, f"# TYPE soc_queue_depth gauge\nsoc_queue_depth {depth}\n# TYPE soc_queue_completed_total counter\nsoc_queue_completed_total {done}\n")
        if self.path == "/jobs":
            with connect() as db:
                rows = db.execute("SELECT status, count(*) AS count FROM jobs GROUP BY status").fetchall()
            return self.send(200, {r["status"]: r["count"] for r in rows})
        if self.path.startswith("/jobs/"):
            try:
                ident = int(self.path.split("/")[-1])
            except ValueError:
                return self.send(400, {"error": "invalid job id"})
            with connect() as db:
                row = db.execute("SELECT * FROM jobs WHERE id=?", (ident,)).fetchone()
            return self.send(200 if row else 404, dict(row) if row else {"error": "not found"})
        return self.send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/jobs":
            return self.send(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16384:
                return self.send(413, {"error": "invalid body size"})
            body = json.loads(self.rfile.read(length))
            prompt = body["prompt"]
            if not isinstance(prompt, str) or not prompt:
                raise ValueError("prompt must be a nonempty string")
        except (ValueError, KeyError, TypeError):
            return self.send(400, {"error": "expected a JSON object with a prompt"})
        with connect() as db:
            cur = db.execute("INSERT INTO jobs(prompt,status,created) VALUES (?,'queued',?)", (prompt, time.time()))
            ident = cur.lastrowid
        return self.send(201, {"id": ident, "status": "queued"})

    def log_message(self, *args):
        pass


def client(args):
    def call(path, body=None):
        req = urllib.request.Request(args.url + path,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.load(r)
    if args.action == "submit":
        from data import create
        rows = create("test", args.count, 33)
        for row in rows:
            call("/jobs", {"prompt": row["prompt"]})
        print(f"Submitted {args.count} jobs")
    elif args.action == "get":
        print(json.dumps(call(f"/jobs/{args.id}"), indent=2))
    else:
        print(json.dumps(call("/jobs")))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["serve", "submit", "status", "get"])
    p.add_argument("--url", default="http://127.0.0.1:8081")
    p.add_argument("--count", type=int, default=20)
    p.add_argument("--id", type=int, default=1)
    a = p.parse_args()
    if a.action == "serve":
        init()
        threading.Thread(target=worker, daemon=True).start()
        ThreadingHTTPServer((os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8081"))), Handler).serve_forever()
    else:
        client(a)
