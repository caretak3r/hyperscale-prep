import argparse
import json

from data import STATE, implementation

p = argparse.ArgumentParser(description="Calculate costs from a saved load test.")
p.add_argument("--input", default=str(STATE / "loadtest.json"))
p.add_argument("--gpu-hour", type=float, required=True, help="Your assumed or actual cost per GPU hour")
p.add_argument("--concurrency", type=int)
p.add_argument("--output-only", action="store_true", help="Use output tokens as the denominator")
a = p.parse_args()

with open(a.input) as f:
    data = json.load(f)
levels = data["levels"]
if a.concurrency is not None:
    levels = [x for x in levels if x["concurrency"] == a.concurrency]
    if not levels:
        raise SystemExit("That concurrency was not measured")
    level = levels[0]
else:
    healthy = [x for x in levels if not x["breached"] and not x["errors"]]
    if not healthy:
        raise SystemExit("No level met the target without errors; select one with --concurrency")
    level = max(healthy, key=lambda x: x["output_tokens_per_second"])

training_seconds = 0.0
for path in sorted((STATE / "runs").glob("*/events.jsonl")):
    for line in path.read_text().splitlines():
        event = json.loads(line)
        if event.get("event") == "exit":
            training_seconds += event["elapsed_seconds"]

tokens = level["output_tokens"] if a.output_only else level["total_tokens"]
if tokens <= 0:
    raise SystemExit("No successful tokens were recorded")
result = implementation().cost_report(
    total_tokens=tokens,
    elapsed_seconds=level["elapsed_seconds"],
    resolved_cases=level["resolved_cases"],
    gpu_dollars_per_hour=a.gpu_hour,
    training_dollars=training_seconds / 3600 * a.gpu_hour,
)
result.update({
    "concurrency": level["concurrency"],
    "mock": data.get("mock", False),
    "token_denominator": "output" if a.output_only else "input and output",
    "gpu_dollars_per_hour": a.gpu_hour,
    "output_tokens_per_second": level["output_tokens_per_second"],
    "training_seconds_recorded": training_seconds,
    "training_dollars": training_seconds / 3600 * a.gpu_hour,
    "assumed_lifetime_resolved_cases": 10000,
})
(STATE / "cost.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))

with open(STATE / "cost.md", "w") as f:
    f.write("# Serving and cost report\n\n")
    if result["mock"]:
        f.write("**Mock data; not a GPU benchmark.**\n\n")
    f.write("| Measurement | Value |\n|---|---|\n")
    for k, v in result.items():
        f.write(f"| {k} | {v} |\n")
