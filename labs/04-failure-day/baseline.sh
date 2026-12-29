#!/usr/bin/env bash
# Record a healthy baseline before any drill: nodes, pods, queue, and audit state.
source "$(dirname "$0")/lib.sh"
guard
dir="$OUT/baseline-$(stamp)"
mkdir -p "$dir"

"${K[@]}" get nodes -o wide > "$dir/nodes.txt"
"${K[@]}" get pods -A -o wide > "$dir/pods.txt"
"${K[@]}" get events -A --sort-by=.lastTimestamp > "$dir/events.txt" 2>/dev/null || true

for ns in soc-lab soc-eval soc-serving; do
  if "${K[@]}" get namespace "$ns" >/dev/null 2>&1; then
    echo "present" > "$dir/ns-$ns.txt"
  else
    echo "missing" > "$dir/ns-$ns.txt"
  fi
done

if "${K[@]}" -n soc-lab get deployment soc >/dev/null 2>&1; then
  "${K[@]}" -n soc-lab exec deployment/soc -c runner -- /opt/lab/lab verify-audit > "$dir/audit.txt" 2>&1 || true
fi
if "${K[@]}" -n soc-serving get deployment queue >/dev/null 2>&1; then
  "${K[@]}" -n soc-serving exec deployment/queue -- python -c \
    "import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:8081/jobs').read().decode())" \
    > "$dir/queue.txt" 2>&1 || true
  "${K[@]}" -n soc-serving get scaledobject,hpa,deploy > "$dir/serving-scale.txt" 2>&1 || true
fi

echo "Baseline saved in $dir"
for f in "$dir"/*; do echo "== $f"; cat "$f"; done | head -120
