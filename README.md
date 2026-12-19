# ChipAgent

**Open-source post-training pipeline for RTL (Verilog / SystemVerilog) code models.**

ChipAgent turns open RTL corpora into verified code models: every lifecycle stage is
reproducible from scripts in this repository, on a fully open-source stack with
telemetry-first operations.

面向 RTL (Verilog / SystemVerilog) 代码模型的开源后训练管线：生命周期每一阶段都可由本仓库
脚本复现，全开源技术栈，运维以 telemetry 为本。

data -> model -> training -> inference -> harness -> evaluation -> operations

| Stage | Module | Stack |
|---|---|---|
| Data | `data/` | HF datasets, git, DuckDB + Parquet, MinHash, slang/verible, dual-sim verification; Ray Data distributed funnel |
| Model | `docs/model-selection.md` | MiMo-V2.6-Flash (iteration) / MiMo-V2.6-Pro (production), MIT open weights |
| Training | `train/` | verl (Ray + FSDP multi-node, Megatron TP/PP/EP for Pro), SFT mixture, rejection sampling, on-policy distillation (OPD), GRPO / DAPO, progressive dense rewards (syntax -> function -> PPA) |
| Inference | `serve/` | vLLM OpenAI-compatible server (TP / PP / DP + expert parallel, mp or ray executor), shared by rollout / eval / consumers |
| Harness | `harness/`, `sandbox/` | self-built minimal Python harness, Docker EDA sandbox (Icarus + Verilator + cocotb + Yosys + OpenSTA) |
| Evaluation | `eval/` | VerilogEval, RTLLM, CVDP (open split), pass@k reporter with failure attribution |
| Operations | `telemetry/`, `dashboard/` | OpenTelemetry, Prometheus, Grafana, trace store, data/eval kanban, release gates |

## Quickstart

```bash
make sandbox-build     # build the EDA sandbox image
SANDBOX_REPLICAS=4 make sandbox-up   # verification replica pool
make telemetry-up      # collector + prometheus + pushgateway + grafana
make serve             # vLLM endpoint on :8000 (TENSOR_PARALLEL_SIZE / ENABLE_EXPERT_PARALLEL)
make data              # single-node funnel: ingest -> ... -> split -> distilled views
make cluster-up        # KubeRay cluster (or deploy/ray/node.sh on each VM)
make data-ray          # distributed funnel on Ray Data
make train-sft         # verl SFT (plain + CoT + TIR mixture); make ray-sft for multi-node
make serve-teacher     # OPD teacher endpoint on :8001
make opd-audit         # student-teacher KL gap: decide whether OPD is worth compute
make train-opd         # on-policy distillation: dense teacher KL + progressive outcome reward
make train-grpo        # verl GRPO with verifiable rewards (2 nodes); train-grpo-pro: Megatron 8 nodes
make eval              # pass@k suites + reporter + regression gate
make dashboard         # Streamlit kanban: data funnel, eval leaderboard, bad cases
make test lint         # CPU-only checks
```

Step-by-step walkthrough with checks and troubleshooting: `docs/tutorial.md` and the
project homepage. Cluster topology and sizing: `docs/distributed.md`.

Nothing above requires commercial EDA licenses. Commercial tools (VCS / Design Compiler /
PrimeTime / UVM simulators) are supported through the adapter contract in
`docs/eda-semantic-delta.md`, not required.

## Design docs

- `docs/architecture.md` - components, rollout/verification/training decoupling, sync vs async
- `docs/distributed.md` - Ray cluster topology, parallelism axes, sizing math, failure modes
- `docs/tutorial.md` - full walkthrough: clone -> sandbox -> data -> SFT/RFT/OPD/RL -> eval -> ops
- `docs/model-selection.md` - two-line bases, teacher tiers, distillation legality, Pro/Flash relationship
- `docs/training-objectives.md` - SFT / RFT / OPD / RLVR ladder, KL formulation, ablations
- `docs/reward-design.md` - progressive dense reward ladder, anti-hacking, calibration
- `docs/data-spec.md` - sample schema, port metadata, PPA constraints, splits, SFT distilled views
- `docs/scale-and-units.md` - units doctrine and per-stage volume targets
- `docs/eda-semantic-delta.md` - open vs commercial EDA semantics, adapter contract
- `docs/ops-runbook.md` - telemetry, SLOs, retention, bad-case mining, release gates

Every doc has a Chinese counterpart (`*.zh.md`).

## Consumers

`consumers/pi-demo/` shows a third-party coding agent (Pi, MIT) consuming the served endpoint
as an ordinary OpenAI-compatible provider. The harness never depends on it.

## 中文概览

| 阶段 | 模块 | 技术栈 |
|---|---|---|
| 数据 | `data/` | HF datasets, git, DuckDB + Parquet, MinHash, slang/verible, 双仿真验证；Ray Data 分布式漏斗 |
| 模型 | `docs/model-selection.zh.md` | MiMo-V2.6-Flash（迭代线）/ MiMo-V2.6-Pro（生产线），MIT 开源权重 |
| 训练 | `train/` | verl（Ray + FSDP 多节点，Pro 线 Megatron TP/PP/EP）, SFT 混合, 拒绝采样, 在线蒸馏（OPD）, GRPO / DAPO, 递进稠密 reward（语法 -> 功能 -> PPA） |
| 推理 | `serve/` | vLLM OpenAI-compatible 服务（TP / PP / DP + 专家并行，mp 或 ray executor），rollout / 评测 / 消费者共用 |
| Harness | `harness/`, `sandbox/` | 自研最小 Python harness，Docker EDA 沙盒 (Icarus + Verilator + cocotb + Yosys + OpenSTA) |
| 评测 | `eval/` | VerilogEval, RTLLM, CVDP（开源 split），pass@k reporter 带失败归因 |
| 运维 | `telemetry/`, `dashboard/` | OpenTelemetry, Prometheus, Grafana, trace store, 数据/评测看板, 发布门 |

数据 -> 模型 -> 训练 -> 推理 -> Harness -> 评测 -> 运维。快速开始与设计文档见上文
（`make` 目标与 `docs/*.zh.md`）。以上均不需要商业 EDA license；商业工具经
`docs/eda-semantic-delta.zh.md` 的适配器契约支持，而非依赖。