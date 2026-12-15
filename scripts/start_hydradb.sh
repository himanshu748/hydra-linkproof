#!/usr/bin/env bash
# Start a single local HydraDB node (Bolt 127.0.0.1:7687). Uses `graph-node` from PATH
# (or $GRAPH_NODE_BIN) when present, else the published Docker image.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .hydradb/store .hydradb/cache
[ -s .hydradb/auth-token ] || { head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n' > .hydradb/auth-token; chmod 600 .hydradb/auth-token; }
if curl -fsS http://127.0.0.1:9090/readyz >/dev/null 2>&1; then echo "HydraDB already running"; exit 0; fi
BIN="${GRAPH_NODE_BIN:-$(command -v graph-node || true)}"
if [ -n "$BIN" ]; then
  export CLOUD_PROVIDER=local LOCAL_PATH="$PWD/.hydradb/store" GRAPH_NAMESPACE=default GRAPH_ID=default \
    GRAPH_CELL_ID=cell-0 GRAPH_CELLS=cell-0 GRAPH_NODE_ID=node-0 GRAPH_BOLT_NODE_ADDRESSES=node-0=127.0.0.1:7687 \
    GRAPH_ADVERTISED_BOLT_ADDR=127.0.0.1:7687 GRAPH_DATA_CACHE_DIR="$PWD/.hydradb/cache" \
    GRAPH_AUTH_TOKEN_FILE="$PWD/.hydradb/auth-token" GRAPH_ALLOW_PLAINTEXT=true RUST_MIN_STACK=33554432 GRAPH_USAGE_REPORT_ENABLED=false
  nohup "$BIN" > .hydradb/node.log 2>&1 &
else
  docker run -d --name hydradb -p 127.0.0.1:7687:7687 -p 127.0.0.1:9090:9090 \
    -v "$PWD/.hydradb/store:/data" -v "$PWD/.hydradb/auth-token:/run/secrets/auth-token:ro" \
    -e CLOUD_PROVIDER=local -e LOCAL_PATH=/data -e GRAPH_NAMESPACE=default -e GRAPH_ID=default \
    -e GRAPH_CELL_ID=cell-0 -e GRAPH_CELLS=cell-0 -e GRAPH_NODE_ID=node-0 \
    -e GRAPH_ADVERTISED_BOLT_ADDR=127.0.0.1:7687 -e GRAPH_BOLT_NODE_ADDRESSES=node-0=127.0.0.1:7687 \
    -e GRAPH_AUTH_TOKEN_FILE=/run/secrets/auth-token -e GRAPH_ALLOW_PLAINTEXT=true -e GRAPH_USAGE_REPORT_ENABLED=false ghcr.io/hydra-db/hydradb:0.6.0
fi
for i in $(seq 60); do curl -fsS http://127.0.0.1:9090/readyz >/dev/null 2>&1 && { echo "HydraDB ready"; exit 0; }; sleep 1; done
echo "HydraDB did not become ready"; exit 1
