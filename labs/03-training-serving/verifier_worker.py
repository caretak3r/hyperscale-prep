import json
import sys
from pathlib import Path

from data import implementation, read_rows
from querycheck import QueryVerifier

EVENTS = Path(__file__).resolve().parent / ".state" / "events.jsonl"


def main():
    verifier = QueryVerifier(read_rows(EVENTS))
    strict = implementation().strict_reward
    for line in sys.stdin:
        try:
            req = json.loads(line)
            mode = req["mode"]
            if mode not in ("weak", "strict"):
                raise ValueError("unknown verifier mode")
            if len(req["outputs"]) != len(req["expected"]):
                raise ValueError("mismatched verifier inputs")
            rewards = []
            for output, expected in zip(req["outputs"], req["expected"]):
                if mode == "weak":
                    rewards.append(verifier.weak_reward(output, expected))
                else:
                    rewards.append(float(strict(verifier.inspect(output, expected))))
            response = {"rewards": rewards}
        except Exception as exc:
            response = {"error": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(response), flush=True)


if __name__ == "__main__":
    main()
