#!/usr/bin/env python3
"""Sample the local NVIDIA GPU and save readings to .state/gpu.json.

The dollar rate is illustrative. This measures device activity only; it does
not attribute GPU work to individual tenants.
"""
import argparse
import json
import shutil
import subprocess
import sys
import time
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


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--samples", type=int, default=5)
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--usd-per-gpu-hour", type=float, default=3.0,
                   help="illustrative price, not an actual RTX 3090 cost")
    a = p.parse_args()
    if a.samples < 1 or a.interval < 0 or a.usd_per_gpu_hour < 0:
        p.error("samples must be >= 1; interval and price must be >= 0")
    if not shutil.which("nvidia-smi"):
        print("nvidia-smi not found; use the CPU simulation (make baseline REFERENCE=1).")
        return 1
    rows = []
    start = time.monotonic()
    for i in range(a.samples):
        rows.append(sample())
        print(json.dumps(rows[-1]))
        if i + 1 < a.samples:
            time.sleep(a.interval)
    elapsed = time.monotonic() - start
    values = [r["utilization_pct"] for r in rows if r["utilization_pct"] is not None]
    avg = sum(values) / len(values) if values else None
    cost = elapsed / 3600 * a.usd_per_gpu_hour
    summary = {"elapsed_seconds": round(elapsed, 3), "average_utilization_pct": avg,
               "illustrative_cost_usd": round(cost, 6)}
    state = Path(__file__).resolve().parent / ".state"
    state.mkdir(exist_ok=True)
    (state / "gpu.json").write_text(json.dumps({"samples": rows, "summary": summary}, indent=2))
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
