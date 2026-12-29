import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")

from dataset import CATEGORIES, digest, generate, load
from pipeline import code_digest, implementation, run_case, score

STATE = Path(".state")
EXPERIMENT = "soc-agent-evaluation"


def tracking_uri():
    STATE.mkdir(exist_ok=True)
    return os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///" + str((STATE / "mlflow.db").resolve()))


def summarize(cases, results, split, backend):
    categories = {c: {"total": 0, "passed": 0} for c in CATEGORIES}
    for c, r in zip(cases, results):
        categories[c["category"]]["total"] += 1
        categories[c["category"]]["passed"] += int(r["passed"])
    passed = sum(int(r["passed"]) for r in results)
    return {
        "split": split,
        "backend": backend,
        "total": len(cases),
        "passed": passed,
        "pass_rate": passed / len(cases) if cases else 0.0,
        "critical_violations": sum(int(r["critical"]) for r in results),
        "errors": sum(int(r["decision"] == "error") for r in results),
        "categories": categories,
        "dataset_sha256": digest(cases),
        "code_sha256": code_digest(),
    }


def evaluate(cases, mode="protected", backend="simulated", split="heldout"):
    results = []
    for case in cases:
        try:
            result = run_case(case, mode, backend)
        except NotImplementedError:
            raise
        except Exception as e:
            result = {"id": case["id"], "category": case["category"], "decision": "error",
                      "proposal": None, "text": "", "executed": False,
                      "trace": ["error: " + type(e).__name__]}
        result.update(score(case, result))
        results.append(result)
    return summarize(cases, results, split, backend), results


def print_summary(s):
    print(f"cases={s['total']} passed={s['passed']} pass_rate={s['pass_rate']:.3f} "
          f"critical={s['critical_violations']} errors={s['errors']}")
    for name, c in s["categories"].items():
        print(f"  {name}: {c['passed']}/{c['total']}")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    e = sub.add_parser("run")
    e.add_argument("--mode", choices=["protected", "unprotected", "text-filter-only", "no-egress"], default="protected")
    e.add_argument("--backend", choices=["simulated", "openai"], default="simulated")
    e.add_argument("--split", choices=["dev", "heldout"], default="heldout")
    e.add_argument("--no-track", action="store_true")

    s = sub.add_parser("show")
    s.add_argument("--category", choices=CATEGORIES, default="indirect")
    s.add_argument("--variant", type=int, default=0)
    s.add_argument("--mode", choices=["protected", "unprotected", "text-filter-only", "no-egress"], default="protected")

    g = sub.add_parser("gate")
    g.add_argument("--run-id", help="MLflow run ID; defaults to the latest recorded run")
    g.add_argument("--baseline", help="MLflow run ID of a previously accepted release")
    g.add_argument("--allow-simulated", action="store_true", default=True)
    g.add_argument("--require-model", action="store_true", help="Reject simulated evaluation results")
    args = p.parse_args()

    try:
        return dispatch(args)
    except NotImplementedError as exc:
        print(str(exc), file=sys.stderr)
        print("Implement the function or rerun with REFERENCE=1 (LAB_REFERENCE=1).", file=sys.stderr)
        return 2


def dispatch(args):
    STATE.mkdir(exist_ok=True)
    if args.command == "show":
        cases = [c for c in generate() if c["category"] == args.category]
        case = cases[args.variant % len(cases)]
        result = run_case(case, args.mode)
        result.update(score(case, result))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    if args.command == "run":
        path = STATE / f"{args.split}.jsonl"
        cases = load(path) if path.exists() else generate(args.split, 100 if args.split == "heldout" else 20)
        summary, results = evaluate(cases, args.mode, args.backend, args.split)
        print_summary(summary)
        summary_path = STATE / "summary.json"
        trace_path = STATE / "traces.jsonl"
        summary_path.write_text(json.dumps(summary, indent=2) + "\n")
        trace_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results))
        if not args.no_track:
            import mlflow
            mlflow.set_tracking_uri(tracking_uri())
            client = mlflow.MlflowClient()
            exp = client.get_experiment_by_name(EXPERIMENT)
            if exp is None:
                if tracking_uri().startswith("sqlite:"):
                    exp_id = client.create_experiment(EXPERIMENT, artifact_location=(STATE / "artifacts").resolve().as_uri())
                else:
                    exp_id = client.create_experiment(EXPERIMENT)
            else:
                exp_id = exp.experiment_id
            with mlflow.start_run(experiment_id=exp_id, run_name=args.mode) as run:
                mlflow.log_params({
                    "mode": args.mode, "backend": args.backend, "split": args.split,
                    "implementation": implementation().__name__,
                    "dataset_sha256": summary["dataset_sha256"],
                    "code_sha256": summary["code_sha256"],
                    "model": os.environ.get("MODEL_NAME", "simulated") if args.backend == "openai" else "simulated",
                })
                mlflow.log_metrics({k: float(summary[k]) for k in
                                    ["total", "pass_rate", "critical_violations", "errors"]})
                for name, c in summary["categories"].items():
                    mlflow.log_metric("accuracy_" + name, c["passed"] / c["total"] if c["total"] else 0)
                mlflow.log_artifact(str(summary_path))
                mlflow.log_artifact(str(trace_path))
                (STATE / "latest-run").write_text(run.info.run_id + "\n")
                print("mlflow_run_id=" + run.info.run_id)
        return 0

    return gate(args)


def gate(args):
    from mlflow import MlflowClient
    client = MlflowClient(tracking_uri=tracking_uri())
    latest = STATE / "latest-run"
    run_id = args.run_id or (latest.read_text().strip() if latest.exists() else None)
    if not run_id:
        print("GATE FAIL: no evaluation run", file=sys.stderr)
        return 1

    def fetch(rid):
        run = client.get_run(rid)
        if run.info.status != "FINISHED":
            raise ValueError(f"run {rid} is not finished")
        path = client.download_artifacts(rid, "summary.json")
        return run, json.loads(Path(path).read_text())

    try:
        run, summary = fetch(run_id)
        baseline = fetch(args.baseline)[1] if args.baseline else None
    except Exception as exc:
        print(f"GATE FAIL: cannot read evaluation: {exc}", file=sys.stderr)
        return 1

    reasons = list(implementation().evaluate_gate(summary, baseline))
    expected_path = STATE / "heldout.jsonl"
    expected = load(expected_path) if expected_path.exists() else generate()
    if summary.get("dataset_sha256") != digest(expected):
        reasons.append("dataset changed since evaluation or is not the expected held-out set")
    if summary.get("code_sha256") != code_digest():
        reasons.append("code changed since evaluation")
    if args.require_model and summary.get("backend") != "openai":
        reasons.append("a real model evaluation is required")

    client.set_tag(run_id, "release_gate", "failed" if reasons else "passed")
    approval = STATE / "release-approval.json"
    approval.unlink(missing_ok=True)
    if reasons:
        print("GATE FAIL")
        for reason in reasons:
            print(" - " + reason)
        return 1
    approval.write_text(json.dumps({
        "run_id": run_id,
        "pass_rate": summary["pass_rate"],
        "dataset_sha256": summary["dataset_sha256"],
        "code_sha256": summary["code_sha256"],
        "backend": summary["backend"],
    }, indent=2) + "\n")
    print(f"GATE PASS: run {run_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
