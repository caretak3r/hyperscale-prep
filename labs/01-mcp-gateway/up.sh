#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export LAB_UID="$(id -u)" LAB_GID="$(id -g)"
if [[ "${REFERENCE:-0}" == "1" ]]; then
  export BUILD_TAGS=solution BUILD_VARIANT=reference
else
  export BUILD_TAGS="" BUILD_VARIANT=current
fi
command -v docker >/dev/null || { echo "Docker with Compose v2 is required." >&2; exit 1; }

mkdir -p .state/keys .state/data .state/temporal .state/bootstrap
chmod 700 .state
touch .state/bootstrap/bundle.crt .state/bootstrap/join-token

docker compose build gateway1
docker compose run --rm --no-deps -T init /opt/lab/lab keys
docker compose up -d redis openfga temporal spire-server

server() { docker compose exec -T spire-server /opt/spire/bin/spire-server "$@"; }
ready=0
for i in $(seq 1 60); do
  if server healthcheck -socketPath /run/spire/server/private/api.sock >/dev/null 2>&1; then ready=1; break; fi
  sleep 1
done
[[ "$ready" == 1 ]] || { echo "SPIRE server did not start." >&2; docker compose logs spire-server >&2; exit 1; }

server bundle show -socketPath /run/spire/server/private/api.sock -format pem > .state/bootstrap/bundle.crt
if ! docker volume inspect soc-mcp-gateway_spire-agent-data >/dev/null 2>&1 || [[ ! -s .state/bootstrap/join-token ]]; then
  # Create a fresh join token the first time the agent starts.
  server token generate -socketPath /run/spire/server/private/api.sock \
    -spiffeID spiffe://soc.local/host -output json |
    python3 -c 'import json,sys; print(json.load(sys.stdin)["value"])' > .state/bootstrap/join-token
fi
# The Docker daemon mounts these files; keep them readable.
chmod 644 .state/bootstrap/bundle.crt .state/bootstrap/join-token

while read -r role id; do
  if out=$(server entry create -socketPath /run/spire/server/private/api.sock \
      -parentID spiffe://soc.local/host -spiffeID "$id" -selector "unix:path:/opt/lab/$role" 2>&1); then
    echo "registered $id"
  elif grep -q "AlreadyExists" <<<"$out"; then
    echo "already registered $id"
  else
    echo "$out" >&2
    exit 1
  fi
done <<'ENTRIES'
gateway spiffe://soc.local/gateway
mock spiffe://soc.local/mock
operator spiffe://soc.local/operator
agent-a spiffe://soc.local/tenant/tenant-a/agent/triage
agent-b spiffe://soc.local/tenant/tenant-b/agent/triage
analyst-a spiffe://soc.local/tenant/tenant-a/analyst/alice
analyst-b spiffe://soc.local/tenant/tenant-b/analyst/bob
ENTRIES

before=$(docker compose ps -q spire-agent)
docker compose up -d spire-agent
after=$(docker compose ps -q spire-agent)
docker compose run --rm --no-deps -T init /opt/lab/lab fga-init

# Workloads share the SPIRE agent's PID namespace. Recreate them together
# whenever the agent was restarted or the application was rebuilt.
if [[ -n "$before" && "$before" != "$after" ]]; then
  docker compose rm -sf gateway1 gateway2 mock mock-open runner >/dev/null
fi
docker compose up -d --force-recreate mock mock-open gateway1 gateway2

ready=0
for i in $(seq 1 30); do
  if docker compose logs gateway1 | grep -q '"gateway ready"' &&
     docker compose logs gateway2 | grep -q '"gateway ready"'; then
    if docker compose run --rm --no-deps -T runner /opt/lab/agent-a tools >/dev/null 2>&1 &&
       docker compose run --rm --no-deps -T runner /opt/lab/operator state -replica 2 >/dev/null 2>&1; then
      ready=1; break
    fi
  fi
  sleep 2
done
if [[ "$ready" != 1 ]]; then
  echo "The gateways are reachable only after SPIRE issues identities. Check the logs." >&2
  docker compose logs --tail=40 spire-agent gateway1 gateway2 >&2
  # The initial scaffold intentionally cannot accept agent calls until TODO 1 is complete.
  if docker compose run --rm --no-deps -T runner /opt/lab/operator state >/dev/null 2>&1 &&
     docker compose run --rm --no-deps -T runner /opt/lab/operator state -replica 2 >/dev/null 2>&1; then
    echo "Both gateways are running. Agent calls remain blocked until you implement TODO 1." >&2
  else
    exit 1
  fi
fi
echo "Lab 1 is ready. Temporal UI: http://localhost:8233"
