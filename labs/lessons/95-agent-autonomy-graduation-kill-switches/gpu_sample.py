#!/usr/bin/env python3
"""Sample a local GPU while a separate inference workload is running.

Optionally abort one streaming request to a local OpenAI-compatible server.
The client closes its connection when the simulated kill switch trips; this
does not terminate other GPU processes.
"""
import argparse
import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


def sample():
    out = subprocess.check_output([
        "nvidia-smi",
        "--query-gpu=uuid,name,utilization.gpu,memory.used,power.draw",
        "--format=csv,noheader,nounits",
        "-i", "0",
    ], text=True)
    uuid, name, util, mem, power = [x.strip() for x in out.strip().split(",")]

    def num(v):
        try:
            return float(v)
        except ValueError:
            return None

    return {"time": time.time(), "uuid": uuid, "name": name,
            "utilization_pct": num(util), "memory_mib": num(mem), "power_w": num(power)}


def abort_stream(url, model, chunks):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "Count from 1 to 200, one number per line."}],
        "max_tokens": 400,
        "temperature": 0,
        "stream": True,
    }).encode()
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions",
                                 data=body, headers={"Content-Type": "application/json"})
    seen = 0
    started = time.monotonic()
    with urllib.request.urlopen(req, timeout=60) as response:
        for line in response:
            if line.startswith(b"data:") and line[5:].strip() != b"[DONE]":
                seen += 1
                if seen >= chunks:
                    closed = time.monotonic()
                    break
        else:
            closed = time.monotonic()
    return {"stream_chunks_seen": seen,
            "seconds_until_close": round(closed - started, 3),
            "client_connection_closed": True}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--samples", type=int, default=5)
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--url", help="local OpenAI-compatible server, e.g. http://127.0.0.1:8000")
    p.add_argument("--model", help="served model name; required with --url")
    p.add_argument("--abort-after", type=int, default=10, help="close the stream after this many chunks")
    a = p.parse_args()
    if a.samples < 1 or a.interval < 0 or a.abort_after < 1:
        p.error("samples and abort-after must be >= 1; interval must be >= 0")
    if a.url and not a.model:
        p.error("--model is required with --url")
    if not shutil.which("nvidia-smi"):
        print("nvidia-smi not found; use the CPU simulation (make baseline REFERENCE=1).")
        return 1

    rows = [sample()]
    print(json.dumps(rows[-1]))
    abort = None
    if a.url:
        abort = abort_stream(a.url, a.model, a.abort_after)
        print(json.dumps(abort))
    for i in range(1, a.samples):
        time.sleep(a.interval)
        rows.append(sample())
        print(json.dumps(rows[-1]))
    state = Path(__file__).resolve().parent / ".state"
    state.mkdir(exist_ok=True)
    (state / "gpu.json").write_text(json.dumps({"samples": rows, "abort": abort}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
