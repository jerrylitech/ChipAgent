# Distributed architecture

Every heavy stage runs on a cluster: **data on Ray Data, training on verl (Ray + FSDP /
Megatron), inference on vLLM (TP / PP / DP / EP), verification on a sandbox replica pool**.
Single-node scripts remain as the smoke profile; the distributed path is the production path.

## Topology

```
                        +--------------------------------------+
                        | Ray cluster (KubeRay or bare metal)  |
                        |  head (GCS, dashboard, job driver)   |
                        |  cpu workers: Ray Data funnel        |
                        |  gpu workers: verl actor/ref/rollout |
                        +------------------+-------------------+
                                           |
   +-------------------+     HTTP fan-out  |  weight sync (verl native)
   | sandbox pool      |<------------------+------------------>+------------------+
   | N x rtlcodingagent/sim |                   |                   | vLLM student     |
   | Icarus/Verilator  |                   |                   | TP/PP/DP + EP    |
   | cocotb/Yosys/STA  |                   |                   | ray backend if   |
   +-------------------+                   |                   | multi-node       |
                                           |                   +------------------+
   +-------------------+                   |
   | vLLM teacher      |<-- OPD logprobs --+
   | (OPD_TEACHER_*)   |
   +-------------------+
   telemetry: OTel collector -> Prometheus/Grafana; traces -> Parquet; pushgateway (train)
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
  (+ PPA if enabled). The sandbox pool, not the GPU, usually sets step time; size `R*C` so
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
  of magnitude smaller; the sizing table above is our budget, not theirs.
- **Unified trajectory representation**: one schema across rollout frameworks. Our
  rollout records carry the same fields regardless of which simulator or teacher produced
  them, which is what makes the funnel counters and bad-case mining comparable.
- **Training-inference consistency**: the report treats logprob drift between rollout and
  trainer as a first-class failure mode. Our counterpart is the OPD audit
  (`make opd-audit`) plus version pinning at kickoff.

We cite it as public prior art for the topology; none of our configs assume their scale.