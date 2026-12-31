"""Scenarios for the Lesson 7 lab: a local edge proxy in front of a local origin."""
import json
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import labkit

SECRET = "lab07-edge-token"
RULES = [
    {"name": "sqli-union", "field": "query", "contains": "union select", "mode": "block"},
    {"name": "scanner-ua", "field": "header:user-agent", "contains": "sqlmap", "mode": "count"},
    {"name": "select-word", "field": "query", "contains": "select", "mode": "count"},
]


class QuietServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass


class Origin(BaseHTTPRequestHandler):
    locked = False
    impl = None

    def do_GET(self):
        if not self.impl.origin_allows(dict(self.headers), SECRET, Origin.locked):
            self.send_response(403)
            self.end_headers()
            self.wfile.write(b"origin: direct access denied\n")
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"origin: ok\n")

    def log_message(self, *a):
        pass


def make_edge(impl, rate=None, burst=None):
    state = {}
    stats = {"requests": 0, "blocked": 0, "limited": 0, "counted": 0, "lat_ms": []}

    class Edge(BaseHTTPRequestHandler):
        def do_GET(self):
            t0 = time.perf_counter()
            stats["requests"] += 1
            path, _, query = self.path.partition("?")
            req = {"path": path, "query": query, "headers": dict(self.headers)}
            verdict = impl.evaluate_rules(req, RULES)
            if verdict["matched"]:
                stats["counted"] += 1
            client = self.headers.get("x-client-id", self.client_address[0])
            code, body = 200, b"edge: ok\n"
            if verdict["action"] == "block":
                stats["blocked"] += 1
                code, body = 403, b"edge: blocked by rule\n"
            elif rate is not None and not impl.rate_limit(state, client, time.monotonic(), rate, burst):
                stats["limited"] += 1
                code, body = 429, b"edge: rate limited\n"
            else:
                r = urllib.request.Request("http://127.0.0.1:%d%s" % (origin_port, self.path), headers={"x-edge-token": SECRET})
                try:
                    with urllib.request.urlopen(r, timeout=5) as resp:
                        code, body = resp.status, resp.read()
                except urllib.error.HTTPError as e:
                    code, body = e.code, e.read()
            self.send_response(code)
            self.end_headers()
            self.wfile.write(body)
            stats["lat_ms"].append((time.perf_counter() - t0) * 1000)

        def log_message(self, *a):
            pass

    return Edge, stats


origin_port = 0


def start(handler):
    srv = QuietServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def get(port, path, headers=None):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        raise NotImplementedError("a TODO used by the edge or origin is not implemented yet")


TRAFFIC = [
    ("/", {}, "legit"),
    ("/v1/chat?q=hello", {}, "legit"),
    ("/search?q=select+a+plan", {}, "legit"),
    ("/search?q=1+union+select+password", {}, "attack"),
    ("/", {"User-Agent": "sqlmap/1.7"}, "attack"),
]


def run_traffic(impl, rate=None, burst=None, flood=0):
    global origin_port
    Origin.impl = impl
    osrv, origin_port = start(Origin)
    Edge, stats = make_edge(impl, rate, burst)
    esrv, edge_port = start(Edge)
    rows = []
    try:
        for path, hdrs, kind in TRAFFIC:
            rows.append([path, hdrs.get("User-Agent", "-"), kind, get(edge_port, path, hdrs)])
        codes = {}
        for i in range(flood):
            c = get(edge_port, "/v1/chat", {"x-client-id": "flooder"})
            codes[c] = codes.get(c, 0) + 1
    finally:
        esrv.shutdown()
        osrv.shutdown()
    return rows, stats, codes


def baseline(impl):
    """Edge with rules, origin unlocked."""
    Origin.locked = False
    labkit.heading("Baseline: requests through the edge")
    rows, stats, _ = run_traffic(impl)
    labkit.table(rows, ["path", "user-agent", "kind", "status"])
    print("\nThe 'select a plan' query matches the count-mode rule select-word. In count mode it is logged, not blocked.")


def drill(impl):
    """Break it: a broad rule in block mode, an L7 flood, and origin bypass."""
    global RULES
    labkit.heading("Drill A: ship select-word in block mode")
    saved = [dict(r) for r in RULES]
    for r in RULES:
        if r["name"] == "select-word":
            r["mode"] = "block"
    rows, _, _ = run_traffic(impl)
    labkit.table(rows, ["path", "user-agent", "kind", "status"])
    fp = [r for r in rows if r[2] == "legit" and r[3] == 403]
    print("\nlegitimate requests blocked (false positives): %d" % len(fp))
    RULES[:] = saved

    labkit.heading("Drill B: L7 flood of valid-looking requests from one client")
    for label, rate, burst in (("no rate limit", None, None), ("rate 20/s, burst 40", 20, 40)):
        _, stats, codes = run_traffic(impl, rate, burst, flood=200)
        print("%s: %s" % (label, ", ".join("%s: %d" % kv for kv in sorted(codes.items()))))

    labkit.heading("Drill C: client bypasses the edge and calls the origin directly")
    Origin.impl = impl
    for locked in (False, True):
        Origin.locked = locked
        osrv, port = start(Origin)
        try:
            direct = get(port, "/v1/chat")
            via_edge = get(port, "/v1/chat", {"x-edge-token": SECRET})
        finally:
            osrv.shutdown()
        print("origin locked=%s: direct client %d, request with edge token %d" % ("yes" if locked else "no", direct, via_edge))
    Origin.locked = False


def security(impl):
    """Hardening: origin lock-down, rule modes and token comparison."""
    labkit.heading("Security: edge hardening checklist")
    checks = [
        ("origin accepts only edge traffic", impl.origin_allows({}, SECRET, True) is False and impl.origin_allows({"x-edge-token": SECRET}, SECRET, True)),
        ("attack query blocked", impl.evaluate_rules({"path": "/", "query": "union select", "headers": {}}, RULES)["action"] == "block"),
        ("new broad rule stays in count mode", all(r["mode"] == "count" for r in RULES if r["name"] == "select-word")),
    ]
    labkit.table([[c, "pass" if ok else "FAIL"] for c, ok in checks], ["check", "result"])
    print("\nAlso: terminate TLS at the edge, require API keys or JWT before inference, and keep rate limits per token as well as per IP.")
    print("The origin token here is a stand-in for private origins, security-group prefix lists or authenticated origin pulls.")


def sre(impl):
    """SRE check: edge availability, latency and WAF false positives."""
    Origin.locked = True
    labkit.heading("SRE: SLIs from the lesson")
    rows, stats, codes = run_traffic(impl, 50, 100, flood=0)
    total = stats["requests"]
    errors = stats["blocked"]
    legit = [r for r in rows if r[2] == "legit"]
    fp = [r for r in legit if r[3] == 403]
    print("requests: %d; blocked by rules: %d" % (total, errors))
    print("edge latency p50 %.2f ms, p99 %.2f ms (local loopback, includes origin call)" % (labkit.percentile(stats["lat_ms"], 50), labkit.percentile(stats["lat_ms"], 99)))
    print("WAF false positives on legitimate requests: %d of %d" % (len(fp), len(legit)))
    print("Example SLOs: edge availability 99.99%; WAF false-positive rate near zero. Availability here counts rule blocks as intended, not errors.")
    Origin.locked = False


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
