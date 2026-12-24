# Distributed architecture

Every heavy stage runs on a cluster: **data on Ray Data, training on verl (Ray + FSDP /
Megatron), inference on vLLM (TP / PP / DP / EP), verification on a sandbox replica pool**.
Single-node scripts remain as the smoke profile; production runs use the distributed path.

## Topology

```mermaid
flowchart TB
    subgraph ray["Ray cluster (KubeRay or bare metal)"]
        head["head (GCS, dashboard, job driver)"]
        cpu["cpu workers: Ray Data funnel"]
        gpu["gpu workers: verl actor/ref/rollout"]
    end
    sandbox["sandbox pool<br/>N x rtlcodingagent/sim<br/>Icarus/Verilator<br/>cocotb/Yosys/STA"]
    student["vLLM student<br/>TP/PP/DP + EP<br/>ray backend if multi-node"]
    teacher["vLLM teacher :8001<br/>(OPD_TEACHER_*)"]
    ray -->|"HTTP fan-out"| sandbox
    ray -->|"weight sync (verl native)"| student
    ray -->|"OPD logprobs"| teacher
    subgraph telemetry["telemetry"]
        otel["OTel collector"] --> promgraf["Prometheus/Grafana"]
        traces["traces"] --> parquet["Parquet"]
        pgw["pushgateway (train)"]
    end
```

| Stage | Framework | Parallelism axis | Where configured |
|---|---|---|---|
| Data funnel | Ray Data `map_batches` | per-stage actor concurrency, autoscaled | `rtlcodingagent/data/ray_data_funnel.py`, `RAY_CONCURRENCY_*` |
| Near-dup / counters | Ray actors (`DedupIndex`, `Stats`) | one shared view, all workers query | `rtlcodingagent/data/ray_data_funnel.py` |
| Verification / PPA | sandbox replica pool | horizontal replicas x in-flight requests | `deploy/sandbox/compose.yml`, `SANDBOX_URLS` |
| SFT / RFT | verl `fsdp_sft_trainer` | FSDP shard DP, `trainer.nnodes` | `rtlcodingagent/train/configs/sft.yaml`, `rft.yaml` |
| RL / OPD (Flash) | verl `main_ppo` | FSDP DP + vLLM rollout TP2/EP | `rtlcodingagent/train/configs/grpo.yaml`, `dapo.yaml`, `opd.yaml` |
| RL (Pro) | verl `main_ppo` | Megatron TP4 x PP2 x EP8, 8 nodes | `rtlcodingagent/train/configs/grpo_pro.yaml` |
| SFT (Pro alt) | ms-swift + DeepSpeed ZeRO-3 | torchrun multi-node | `rtlcodingagent/train/swift_sft.sh`, `rtlcodingagent/train/configs/zero3.json` |
| Inference | vLLM | TP / PP / DP, EP for MoE; `mp` single-node, `ray` multi-node | `rtlcodingagent/serve/launch_vllm.sh`, `rtlcodingagent/serve/launch_teacher.sh` |

## Preset GPU cluster and workload placement

`deploy/infra-baseline.yaml` pins the shared 8-server physical cluster baseline (256 vCPU / 1 TiB CPU pool + 16x H100 training pool + 16x H100 serving pool), and `deploy/ray/cluster.yaml` maps KubeRay pools onto those node labels:

| Physical pool | Nodes | Per-node spec | Total pool | Network / storage |
|---|---|---|---|---|
| `cpu-pool` | 4 | 64 vCPU / 256 GiB / 0 GPU | 256 vCPU / 1 TiB | 25GbE; 2 TB NVMe |
| `gpu-train-pool` | 2 | 96 vCPU / 800 GiB / 8x H100-80G | 192 vCPU / 1.6 TiB / 16x H100 | 200G+ IB/RoCE + NVLink; >= 20 TB shared |
| `gpu-serve-pool` | 2 | 64 vCPU / 512 GiB / 8x H100-80G | 128 vCPU / 1 TiB / 16x H100 | 25GbE+; shared read-only weights |

| Pool | Kubernetes placement | CPU / memory per node | GPU | Replicas |
|---|---|---|---|---|
| head | CPU node group | 8 CPU / 32 GiB | none | 1 |
| cpu-workers | CPU node group, Ray Data funnel | 16 CPU / 64 GiB | none | 4 (min 2, max 16) |
| gpu-workers | GPU node group, verl actor / ref / rollout | 96 CPU / 800 GiB | 8x H100-80G (`nvidia.com/gpu`) | 2 (min 0, max 8, 64 GPU ceiling) |

| Workload | Runtime | Placement | GPU allocation | Scaling rule |
|---|---|---|---|---|
| Data funnel | Ray Data `map_batches` | cpu-workers | no GPU | autoscaled by Ray Data queue depth |
| SFT / RFT | verl FSDP | gpu-workers, one whole node per job | Flash 2 nodes = 16 H100 | gang allocate 8 GPUs per node |
| RL / OPD | verl Megatron + vLLM rollout | gpu-workers | Flash 2 nodes = 16 H100; Pro 8 nodes = 64 H100 | whole-node allocation; teacher separate |
| Inference serving | vLLM student / teacher | serving GPU node group | student 16 GPUs; teacher 4 GPUs | kept separate from training |
| Verification sandbox | Docker `rtlcodingagent/sim` | Compose or Kubernetes CPU pool | no GPU, 4 CPU / 8 GiB per replica | HTTP fan-out; default 4, example 8 replicas |
| Telemetry | OTel / Prometheus / Grafana | Kubernetes CPU services | no GPU | fixed small footprint |

Docker images and Kubernetes requests follow the same split: data and sandbox
pods request CPU and memory only and are pinned to the CPU node group; training
and inference pods request `nvidia.com/gpu` and are pinned to the GPU node
group. `SANDBOX_URLS` points the trainer or funnel at the CPU sandbox pool, so
sandbox replicas scale without consuming GPU quota. Training jobs do not share
GPUs with sandbox or telemetry.

## Bringing up a cluster

Kubernetes (KubeRay):

```bash
make cluster-up                       # kubectl apply -f deploy/ray/cluster.yaml
kubectl -n rtlcodingagent get raycluster   # head + cpu/gpu worker groups
export RAY_ADDRESS=http://<head-svc>:8265
```

Bare metal / VMs:

```bash
RAY_ROLE=head bash deploy/ray/node.sh                     # head node
RAY_ROLE=worker RAY_HEAD_IP=10.0.0.1 bash deploy/ray/node.sh   # each worker
```

Submit any entrypoint as a Ray job (driver on the head, workers across the cluster):

```bash
make data-ray        # ray job submit ... python -m rtlcodingagent.data.ray_data_funnel
make ray-grpo        # ray job submit ... python -m verl.trainer.main_ppo --config rtlcodingagent/train/configs/grpo.yaml
```

Sandbox pool (verification is the throughput bottleneck, scale it independently):

```bash
make sandbox-build
SANDBOX_REPLICAS=8 make sandbox-up
export SANDBOX_URLS=http://localhost:8080,http://localhost:8081,...,http://localhost:8087
```

## Sizing math

- **Funnel throughput** = min(teacher API throughput, verification throughput). Verification:
  each sample pays 2 sims; with p95 sim walltime `t` and `R` replicas x `C` in-flight requests
  per replica, throughput ≈ `R*C/t` samples/s. Example: `t=30s`, `R=4`, `C=4` → 0.53 samples/s
  → 1e5 samples ≈ 52 h; `R=16` → ≈ 13 h. Scale replicas before scaling Ray workers.
- **RL step**: batch 64 prompts x G=8 = 512 trajectories; each trajectory ends in a dual-sim
  (+ PPA if enabled). The sandbox pool usually sets step time, not the GPU; size `R*C` so
  verification finishes inside the rollout window, otherwise async DAPO staleness grows.
- **GPU lines**: Flash 2 nodes x 8 H100 (FSDP + rollout TP2/EP); Pro 8 nodes x 8 H100
  (Megatron TP4 x PP2 x EP8). Teacher: separate 8-16 H100 vLLM endpoint or API.
- **Ray object store**: funnel batches are small (text rows); if spilling appears, raise
  `object_store_memory` or lower `RAY_CONCURRENCY_*` batch pressure, not worker count.

## Failure modes and mitigations

| Symptom | Cause | Mitigation |
|---|---|---|
| Funnel stalls at dedup | `DedupIndex` actor is a single shared view | shard the index by MinHash band prefix if corpus > 1e7; exact-hash dedup can move to a Ray `groupby` |
| NCCL timeout / hang | cross-node fabric or straggler rank | `NCCL_ASYNC_ERROR_HANDLING=1`, check IB/RoCE, lower micro-batch, verl checkpoint resume |
| vLLM KV-cache OOM | `max_model_len` x concurrency too large | lower `MAX_MODEL_LEN`, `GPU_MEMORY_UTILIZATION`, or raise TP |
| Sim timeouts spike | long-tail RTL / undersized pool | per-task timeout + batch deadline (already in sandbox), scale replicas, alert `SandboxTimeoutRate` |
| Disagreement spike | reward-hacking or TB semantic drift | `DualSimDisagreement` alert; quarantine TBs, re-verify (`docs/eda-semantic-delta.md`) |
| All-zero advantage groups | hard task, whole group fails at same stage | progressive reward keeps partial credit (`docs/reward-design.md`); DAPO `filter_groups` resamples |
| Head node loss | GCS single point | KubeRay GCS fault tolerance / restart; jobs resubmit from checkpoints |
| Teacher logprob misalignment | chat-template/tokenizer drift | OPD audit (`make opd-audit`) before spending RL compute |

## What is deliberately NOT distributed

- PPA per candidate: one container job (yosys + STA); parallelism is across candidates via the
  pool, not inside a single synthesis run.
- Funnel counters store: DuckDB single writer on the driver (`rtlcodingagent/data/funnel_counters.py`); workers push
  counts through the `Stats` actor.
- Eval reporter: single process over the shared endpoint; pass@k sampling concurrency is
  request-level, not a separate cluster.

Exact verl / vLLM parallelism keys are pinned at kickoff against the installed versions
(same convention as `rtlcodingagent/train/configs/opd.yaml`); the topology and sizing above are version-independent.

## Public reference: MiMo-V2.6 RL infrastructure

The public MiMo-V2.6 report ([arXiv:2610.11959](https://arxiv.org/abs/2610.11959)) describes
the large-scale end of the same architecture family we use:

- **Async RL at scale**: 1,568 samples and 2.7–3.7B tokens per step at up to 1M context,
  with decoupled control/data planes and multi-framework rollout. Our Ray + verl + vLLM
  split mirrors the decoupling (rollout pool vs trainer vs sandbox pool) at a few orders
  of magnitude smaller; the sizing table above is our own budget and does not reflect theirs.
- **Unified trajectory representation**: one schema across rollout frameworks. Our
  rollout records carry the same fields regardless of which simulator or teacher produced
  them, so the funnel counters and bad-case mining stay comparable.
- **Training-inference consistency**: the report treats logprob drift between rollout and
  trainer as a first-class failure mode. Our counterpart is the OPD audit
  (`make opd-audit`) plus version pinning at kickoff.

We cite it as public prior art for the topology; none of our configs assume their scale.