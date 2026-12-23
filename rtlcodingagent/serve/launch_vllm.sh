#!/usr/bin/env bash
# One endpoint for rollout sampling, evaluation and external consumers.
#
# Single node, tensor parallel:   TENSOR_PARALLEL_SIZE=8 bash rtlcodingagent/serve/launch_vllm.sh
# MoE expert parallel (EP size = TP x DP when enabled):
#   TENSOR_PARALLEL_SIZE=1 DATA_PARALLEL_SIZE=8 ENABLE_EXPERT_PARALLEL=1 bash rtlcodingagent/serve/launch_vllm.sh
# Multi node: start Ray on every node first (deploy/ray/node.sh), export VLLM_HOST_IP=<node ip>
# on each, then on the head:
#   DISTRIBUTED_EXECUTOR_BACKEND=ray TENSOR_PARALLEL_SIZE=16 bash rtlcodingagent/serve/launch_vllm.sh
set -euo pipefail
MODEL="${MODEL:-XiaomiMiMo/MiMo-V2.6-Flash}"
TP="${TENSOR_PARALLEL_SIZE:-1}"
PP="${PIPELINE_PARALLEL_SIZE:-1}"
DP="${DATA_PARALLEL_SIZE:-1}"
BACKEND="${DISTRIBUTED_EXECUTOR_BACKEND:-mp}"
ARGS=(
  --host 0.0.0.0 --port "${PORT:-8000}"
  --max-model-len "${MAX_MODEL_LEN:-32768}"
  --gpu-memory-utilization "${GPU_MEMORY_UTILIZATION:-0.9}"
  --tensor-parallel-size "$TP" --pipeline-parallel-size "$PP" --data-parallel-size "$DP"
  --distributed-executor-backend "$BACKEND"
  --trust-remote-code --enable-metrics
)
if [ "${ENABLE_EXPERT_PARALLEL:-0}" = "1" ]; then
  ARGS+=(--enable-expert-parallel)
fi
exec vllm serve "$MODEL" "${ARGS[@]}"