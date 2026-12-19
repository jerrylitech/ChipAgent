#!/usr/bin/env bash
# Bare-metal / VM alternative to KubeRay: start a Ray node.
#   head:   RAY_ROLE=head bash deploy/ray/node.sh
#   worker: RAY_ROLE=worker RAY_HEAD_IP=10.0.0.1 bash deploy/ray/node.sh
set -euo pipefail
ROLE="${RAY_ROLE:-head}"
PORT="${RAY_PORT:-6379}"
CPUS="${RAY_NUM_CPUS:-16}"
GPUS="${RAY_NUM_GPUS:-0}"
if [ "$ROLE" = "head" ]; then
  exec ray start --head --port="$PORT" --num-cpus="$CPUS" --num-gpus="$GPUS" \
    --dashboard-host=0.0.0.0 --include-dashboard=true
fi
exec ray start --address="${RAY_HEAD_IP:?set RAY_HEAD_IP}:${PORT}" \
  --num-cpus="$CPUS" --num-gpus="$GPUS"