#!/usr/bin/env bash
# Optional drill 4: delete the vLLM pod while jobs are queued and watch recovery.
source "$(dirname "$0")/lib.sh"
guard
if ! "${K[@]}" -n soc-serving get deployment vllm >/dev/null 2>&1; then
  echo "Lab 3 serving stack is not running in soc-serving." >&2
  exit 1
fi
log "before"
"${K[@]}" -n soc-serving get deploy vllm queue
"${K[@]}" -n soc-serving delete pod -l app=vllm --wait=false
for i in $(seq 1 24); do
  printf '%s ' "$(date +%H:%M:%S)"
  "${K[@]}" -n soc-serving get pods --no-headers | tr '\n' ';'
  echo
  sleep 5
done
"${K[@]}" -n soc-serving get events --sort-by=.lastTimestamp | tail -20
