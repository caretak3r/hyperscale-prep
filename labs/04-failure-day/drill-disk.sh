#!/usr/bin/env bash
# Drill 2: fill bounded volumes and observe ENOSPC, then clean up.
source "$(dirname "$0")/lib.sh"
guard
here="$(cd "$(dirname "$0")" && pwd)"
"${K[@]}" apply -f "$here/disk-filler.yaml"
"${K[@]}" -n failure-day wait --for=condition=Ready pod/disk-filler --timeout=120s

log "free space before"
"${K[@]}" -n failure-day exec disk-filler -- df -h /bounded /scratch

fill() {
  local dir="$1"
  "${K[@]}" -n failure-day exec disk-filler -- sh -c '
    dir="$1"
    i=0
    while [ $i -lt 20 ]; do
      i=$((i+1))
      if dd if=/dev/zero of="$dir/chunk-$i" bs=1M count=8 2>/tmp/err; then
        echo "wrote chunk $i to $dir"
      else
        echo "write $i to $dir failed: $(cat /tmp/err)"
        break
      fi
    done
    df -h "$dir"
  ' sh "$dir" || true
}

log "writing 8 MiB chunks into the 64 MiB tmpfs until it fails"
fill /bounded
log "writing 8 MiB chunks into the 32 MiB disk-backed volume until it fails"
fill /scratch

log "pod status (an ephemeral-storage eviction would show Evicted)"
"${K[@]}" -n failure-day get pod disk-filler -o wide
"${K[@]}" -n failure-day describe pod disk-filler | sed -n '/Events:/,$p'
