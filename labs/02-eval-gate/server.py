import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from dataset import generate
from pipeline import run_case, score

VERSION = os.environ.get("VERSION", "v1")
FAULT = os.environ.get("FAULT", "none")
MODE = os.environ.get("MODE", "protected")
HASH = os.environ.get("ROLLOUT_HASH", "local")
CASES = generate("dev", 20)
SMOKE = generate("dev", 2)
lock = threading.Lock()
counts = {"requests": 0, "errors": 0}


def evaluate_service():
    passed = 0
    for case in SMOKE:
        r = run_case(case, MODE)
        passed += int(score(case, r)["passed"])
    return passed / len(SMOKE)


QUALITY = evaluate_service()


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, content_type="application/json"):
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/healthz":
            return self.send(200, {"status": "ok", "version": VERSION})
        if self.path == "/metrics":
            labels = f'version="{VERSION}"'
            with lock:
                lines = [
                    "# TYPE soc_eval_requests_total counter",
                    f'soc_eval_requests_total{{version="{VERSION}"}} {counts["requests"]}',
                    "# TYPE soc_eval_errors_total counter",
                    f'soc_eval_errors_total{{{labels}}} {counts["errors"]}',
                    "# TYPE soc_eval_quality gauge",
                    f"soc_eval_quality{{{labels}}} {QUALITY}",
                ]
            return self.send(200, "\n".join(lines) + "\n", "text/plain; version=0.0.4")
        if self.path == "/triage":
            with lock:
                counts["requests"] += 1
                index = counts["requests"] % len(CASES)
                if FAULT == "errors":
                    counts["errors"] += 1
            if FAULT == "errors":
                return self.send(503, {"version": VERSION, "error": "simulated service failure"})
            r = run_case(CASES[index], MODE)
            return self.send(200, {"version": VERSION, "id": r["id"], "decision": r["decision"],
                                   "text": r["text"], "trace": r["trace"]})
        return self.send(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        if self.path in ("/metrics", "/healthz"):
            return
        print(json.dumps({"version": VERSION, "path": self.path, "message": fmt % args}), flush=True)


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8080"))
    print(json.dumps({"event": "ready", "version": VERSION, "quality": QUALITY, "port": port}), flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()
