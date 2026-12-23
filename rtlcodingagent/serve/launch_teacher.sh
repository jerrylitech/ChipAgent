#!/usr/bin/env bash
# Second endpoint: the OPD teacher (docs/training-objectives.md). Students never share it.
#   TENSOR_PARALLEL_SIZE=8 ENABLE_EXPERT_PARALLEL=1 bash rtlcodingagent/serve/launch_teacher.sh
set -euo pipefail
MODEL="${MODEL:-XiaomiMiMo/MiMo-V2.6-Pro}"
TP="${TENSOR_PARALLEL_SIZE:-1}"
DP="${DATA_PARALLEL_SIZE:-1}"
ARGS=(
  --host 0.0.0.0 --port "${PORT:-8001}"
  --max-model-len "${MAX_MODEL_LEN:-16384}"
  --gpu-memory-utilization "${GPU_MEMORY_UTILIZATION:-0.9}"
  --tensor-parallel-size "$TP" --data-parallel-size "$DP"
  --distributed-executor-backend "${DISTRIBUTED_EXECUTOR_BACKEND:-mp}"
  --max-num-seqs 64 --trust-remote-code --enable-metrics
)
if [ "${ENABLE_EXPERT_PARALLEL:-0}" = "1" ]; then
  ARGS+=(--enable-expert-parallel)
fi
exec vllm serve "$MODEL" "${ARGS[@]}"