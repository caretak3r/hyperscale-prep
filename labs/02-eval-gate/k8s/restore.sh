#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
CLUSTER="${CLUSTER:-hyperscale-labs}"
python3 - <<'PY'
from pathlib import Path
import json
r = json.loads(Path(".state/previous-rollout.json").read_text())["items"][0]
Path(".state/restore.json").write_text(json.dumps({"spec": {
    "template": r["spec"]["template"], "strategy": r["spec"]["strategy"]
}}))
PY
kubectl --context "kind-$CLUSTER" -n soc-eval patch rollout triage --type merge --patch-file .state/restore.json
cp .state/previous-rollout.json .state/current-rollout.json
