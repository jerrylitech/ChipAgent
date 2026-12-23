#!/usr/bin/env bash
# Pro-line SFT alternative on ms-swift + DeepSpeed ZeRO-3 (torchrun, multi-node).
#   NNODES=8 NPROC_PER_NODE=8 NODE_RANK=0 MASTER_ADDR=10.0.0.1 bash rtlcodingagent/train/swift_sft.sh
set -euo pipefail
exec torchrun \
  --nnodes="${NNODES:-1}" --nproc_per_node="${NPROC_PER_NODE:-8}" \
  --node_rank="${NODE_RANK:-0}" --master_addr="${MASTER_ADDR:-127.0.0.1}" \
  --master_port="${MASTER_PORT:-29500}" \
  -m swift.cli.sft \
  --model "${MODEL:-XiaomiMiMo/MiMo-V2.6-Pro}" \
  --dataset artifacts/sft/mixture/train.jsonl \
  --val_dataset artifacts/sft/val.jsonl \
  --train_type full --torch_dtype bfloat16 \
  --deepspeed rtlcodingagent/train/configs/zero3.json \
  --num_train_epochs 2 --per_device_train_batch_size 1 --gradient_accumulation_steps 8 \
  --learning_rate 1.0e-5 --max_length 8192 \
  --gradient_checkpointing true --save_steps 200 --output_dir artifacts/ckpt/sft-pro