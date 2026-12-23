#!/usr/bin/env bash
# Submit any pipeline entrypoint to the Ray cluster as a job (driver runs on the head node).
#   bash deploy/ray/job.sh rtlcodingagent.data.ray_data_funnel
#   bash deploy/ray/job.sh verl.trainer.main_ppo --config rtlcodingagent/train/configs/grpo.yaml
set -euo pipefail
ADDRESS="${RAY_ADDRESS:-http://127.0.0.1:8265}"
ENTRY="${1:?usage: job.sh <module> [args...]}"
shift || true
exec ray job submit --address "$ADDRESS" --no-wait -- \
  python -m "$ENTRY" "$@"