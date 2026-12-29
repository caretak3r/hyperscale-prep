import json
import os
import select
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Sandbox:
    """A persistent verifier process. Model completions are treated only as JSON data."""

    def __init__(self, mode=None, timeout=15):
        self.mode = mode or os.environ.get("VERIFIER", "docker")
        if not (ROOT / ".state" / "events.jsonl").exists():
            raise SystemExit("Missing .state/events.jsonl. Run make data first.")
        self.timeout = timeout
        self.name = "soc-verifier-" + uuid.uuid4().hex[:10]
        self.process = None

    def __enter__(self):
        ref = "1" if os.environ.get("LAB_REFERENCE") == "1" else "0"
        if self.mode == "docker":
            cmd = [
                "docker", "run", "--rm", "-i", "--name", self.name,
                "--network", "none", "--read-only", "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges",
                "--pids-limit", "32", "--memory", "128m", "--cpus", "1",
                "--user", f"{os.getuid()}:{os.getgid()}",
                "-e", f"LAB_REFERENCE={ref}",
                "-e", "PYTHONDONTWRITEBYTECODE=1",
                "-w", "/app",
            ]
            for name in ["data.py", "exercises.py", "reference_solution.py", "verifier_worker.py", "querycheck.py"]:
                cmd += ["-v", f"{ROOT / name}:/app/{name}:ro"]
            cmd += ["-v", f"{ROOT / '.state' / 'events.jsonl'}:/app/.state/events.jsonl:ro"]
            cmd += ["python:3.13-slim", "python", "-u", "/app/verifier_worker.py"]
            env = None
        elif self.mode == "local":
            print("WARNING: local verifier is a subprocess, not a security sandbox.", file=sys.stderr)
            cmd = [sys.executable, "-u", str(ROOT / "verifier_worker.py")]
            env = {"PATH": os.environ.get("PATH", ""), "LAB_REFERENCE": ref, "PYTHONDONTWRITEBYTECODE": "1"}
        else:
            raise ValueError("VERIFIER must be docker or local")
        self.process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        cwd=ROOT, env=env, bufsize=0)
        self.buffer = b""
        return self

    def verify(self, outputs, expected, mode="strict"):
        req = {"outputs": outputs, "expected": expected, "mode": mode}
        self.process.stdin.write((json.dumps(req) + "\n").encode())
        self.process.stdin.flush()
        import time
        deadline = time.monotonic() + (90 if self.mode == "docker" and not getattr(self, "started", False) else self.timeout)
        while b"\n" not in self.buffer:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("verifier timed out")
            ready, _, _ = select.select([self.process.stdout], [], [], remaining)
            if not ready:
                raise TimeoutError("verifier timed out")
            chunk = os.read(self.process.stdout.fileno(), 65536)
            if not chunk:
                raise RuntimeError("verifier exited; check Docker and the verifier logs")
            self.buffer += chunk
        self.started = True
        line, self.buffer = self.buffer.split(b"\n", 1)
        response = json.loads(line)
        if "error" in response:
            if "NotImplementedError" in response["error"]:
                raise NotImplementedError(response["error"])
            raise RuntimeError(response["error"])
        return response["rewards"]

    def __exit__(self, *args):
        if self.mode == "docker":
            subprocess.run(["docker", "rm", "-f", self.name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if self.process:
            try:
                self.process.stdin.close()
            except Exception:
                pass
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            self.process.stdout.close()
