import argparse
import concurrent.futures
import html
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

from data import STATE, implementation, read_rows
from querycheck import QueryVerifier


def stream_request(url, model, prompt, timeout=120, force_tokens=False):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": 96,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if force_tokens:
        body.update(min_tokens=96, ignore_eos=True)
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    first = None
    text = []
    usage = None
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            for raw in response:
                line = raw.decode().strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                event = json.loads(payload)
                if event.get("error"):
                    raise RuntimeError(str(event["error"]))
                if event.get("usage"):
                    usage = event["usage"]
                for choice in event.get("choices", []):
                    content = (choice.get("delta") or {}).get("content") or ""
                    if content:
                        if first is None:
                            first = time.perf_counter()
                        text.append(content)
        if first is None or usage is None:
            raise RuntimeError("stream ended without content or token usage")
        return {
            "ok": True, "ttft": first - started, "latency": time.perf_counter() - started,
            "output_tokens": usage["completion_tokens"],
            "prompt_tokens": usage["prompt_tokens"],
            "text": "".join(text),
        }
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}",
                "latency": time.perf_counter() - started}


def percentile(values, p):
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(p / 100 * len(ordered)) - 1)
    return ordered[index]


def hardware():
    try:
        return subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
            text=True, timeout=5,
        ).strip()
    except Exception:
        return platform.platform()


def render(report, path):
    rows = []
    traces = report["levels"]
    maximum = max([x["output_tokens_per_second"] for x in traces] + [1e-9])
    for x in traces:
        def fmt(v, scale=1):
            return "n/a" if v is None else f"{v * scale:.2f}"
        width = 100 * x["output_tokens_per_second"] / maximum
        rows.append(
            f"<tr><td>{x['concurrency']}</td><td>{x['success']}</td><td>{x['errors']}</td>"
            f"<td><div class='bar' style='width:{width:.1f}%'></div>{fmt(x['output_tokens_per_second'])}</td>"
            f"<td>{fmt(x['p50_ttft'],1000)}</td><td>{fmt(x['p99_ttft'],1000)}</td>"
            f"<td>{fmt(x['mean_ttft'],1000)}</td><td>{'yes' if x['breached'] else 'no'}</td></tr>"
        )
    page = """<!doctype html><html lang="en"><meta charset="utf-8"><title>vLLM load test</title>
<style>body{font:16px system-ui;margin:40px;color:#172033}table{border-collapse:collapse;width:100%}
th,td{border:1px solid #ccd3df;padding:10px;text-align:left}.bar{height:12px;background:#2563eb;margin-bottom:4px}</style>
<h1>vLLM load test</h1>"""
    page += f"<p>Model: {html.escape(report['model'])}<br>Hardware: {html.escape(report['hardware'])}<br>"
    page += f"Measured at: {html.escape(report['timestamp'])}<br>p99 TTFT target: {report['ttft_target']*1000:.0f} ms</p>"
    if report.get("mock"):
        page += "<p><strong>Mock server: these measurements are not GPU benchmark results.</strong></p>"
    page += "<table><tr><th>Concurrency</th><th>Success</th><th>Errors</th><th>Output tokens/sec</th>"
    page += "<th>p50 TTFT (ms)</th><th>p99 TTFT (ms)</th><th>Mean TTFT (ms)</th><th>Target exceeded</th></tr>"
    page += "".join(rows) + "</table></html>"
    Path(path).write_text(page)


def run(args):
    rows = read_rows(STATE / "test.jsonl")
    strict = implementation().strict_reward
    qv = QueryVerifier(read_rows(STATE / "events.jsonl"))
    warmup = stream_request(args.url, args.model, rows[0]["prompt"], args.timeout)
    if not warmup["ok"]:
        raise SystemExit("Warmup failed: " + warmup["error"])
    report = {
        "model": args.model, "url": args.url, "hardware": hardware(),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "ttft_target": args.ttft, "mock": args.mock,
        "fixed_output_length": args.fixed_output_length,
        "levels": [], "first_breach": None,
    }
    for concurrency in [int(x) for x in args.concurrency.split(",")]:
        count = max(args.requests, concurrency * 4)

        def one(i):
            row = rows[i % len(rows)]
            prompt = row["prompt"] + f"\nRequest identifier: {uuid.uuid4().hex}"
            result = stream_request(args.url, args.model, prompt, args.timeout, args.fixed_output_length)
            result["correct"] = bool(result["ok"] and strict(qv.inspect(result["text"], row["expected"])) == 1.0)
            return result

        began = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
            results = list(pool.map(one, range(count)))
        elapsed = time.perf_counter() - began
        good = [r for r in results if r["ok"]]
        ttft = [r["ttft"] for r in good]
        output_tokens = sum(r["output_tokens"] for r in good)
        total_tokens = sum(r["output_tokens"] + r["prompt_tokens"] for r in good)
        p99 = percentile(ttft, 99)
        level = {
            "concurrency": concurrency, "requests": count, "success": len(good),
            "errors": count - len(good), "elapsed_seconds": elapsed,
            "output_tokens": output_tokens, "total_tokens": total_tokens,
            "output_tokens_per_second": output_tokens / elapsed,
            "p50_ttft": percentile(ttft, 50), "p99_ttft": p99,
            "mean_ttft": statistics.mean(ttft) if ttft else None,
            "resolved_cases": sum(int(r["correct"]) for r in results),
            "breached": p99 is None or p99 > args.ttft,
            "error_examples": [r["error"] for r in results if not r["ok"]][:3],
        }
        report["levels"].append(level)
        print(json.dumps(level), flush=True)
        if level["breached"] or level["errors"]:
            if level["breached"]:
                report["first_breach"] = concurrency
            if not args.continue_after_breach:
                break

    STATE.mkdir(exist_ok=True)
    (STATE / "loadtest.json").write_text(json.dumps(report, indent=2))
    render(report, STATE / "loadtest.html")
    if report["first_breach"] is not None:
        print(f"First p99 TTFT breach at concurrency {report['first_breach']}")
    else:
        print("No p99 TTFT breach observed at the completed concurrency levels")
    print("Saved .state/loadtest.json and .state/loadtest.html")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--url", default=os.environ.get("VLLM_URL", "http://127.0.0.1:8000"))
    p.add_argument("--model", default="soc-model")
    p.add_argument("--concurrency", default="1,2,4,8,16,32,64")
    p.add_argument("--requests", type=int, default=100)
    p.add_argument("--ttft", type=float, default=1.0, help="Example p99 TTFT target in seconds")
    p.add_argument("--timeout", type=float, default=120)
    p.add_argument("--continue-after-breach", action="store_true")
    p.add_argument("--fixed-output-length", action="store_true")
    p.add_argument("--mock", action="store_true", help="Label results as coming from the mock server")
    a = p.parse_args()
    try:
        run(a)
    except NotImplementedError as e:
        sys.exit(str(e))
