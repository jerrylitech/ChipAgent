# 分布式架构

所有重负载阶段都跑在集群上：**数据用 Ray Data，训练用 verl（Ray + FSDP / Megatron），
推理用 vLLM（TP / PP / DP / EP），验证用沙盒副本池**。单机脚本保留为 smoke profile，
分布式路径用于生产运行。

## 拓扑

```mermaid
flowchart TB
    subgraph ray["Ray 集群（KubeRay 或裸机）"]
        head["head（GCS、dashboard、job driver）"]
        cpu["cpu workers：Ray Data 数据漏斗"]
        gpu["gpu workers：verl actor/ref/rollout"]
    end
    sandbox["沙盒池<br/>N x rtlcodingagent/sim<br/>Icarus/Verilator<br/>cocotb/Yosys/STA"]
    student["vLLM 学生<br/>TP/PP/DP + EP<br/>多节点用 ray backend"]
    teacher["vLLM 教师 :8001<br/>(OPD_TEACHER_*)"]
    ray -->|"HTTP 扇出"| sandbox
    ray -->|"权重同步（verl 原生）"| student
    ray -->|"OPD logprobs"| teacher
    subgraph telemetry["遥测"]
        otel["OTel collector"] --> promgraf["Prometheus/Grafana"]
        traces["trace"] --> parquet["Parquet"]
        pgw["pushgateway（train）"]
    end
```

| 阶段 | 框架 | 并行轴 | 配置位置 |
|---|---|---|---|
| 数据漏斗 | Ray Data `map_batches` | 逐 stage actor 并发，自动扩缩 | `rtlcodingagent/data/ray_data_funnel.py`、`RAY_CONCURRENCY_*` |
| 近重去重 / 计数 | Ray actor（`DedupIndex`、`Stats`） | 全局单一视图，所有 worker 查询 | `rtlcodingagent/data/ray_data_funnel.py` |
| 验证 / PPA | 沙盒副本池 | 水平副本数 x 在途请求数 | `deploy/sandbox/compose.yml`、`SANDBOX_URLS` |
| SFT / RFT | verl `fsdp_sft_trainer` | FSDP 分片 DP，`trainer.nnodes` | `rtlcodingagent/train/configs/sft.yaml`、`rft.yaml` |
| RL / OPD（Flash） | verl `main_ppo` | FSDP DP + vLLM rollout TP2/EP | `rtlcodingagent/train/configs/grpo.yaml`、`dapo.yaml`、`opd.yaml` |
| RL（Pro） | verl `main_ppo` | Megatron TP4 x PP2 x EP8，8 节点 | `rtlcodingagent/train/configs/grpo_pro.yaml` |
| SFT（Pro 备选） | ms-swift + DeepSpeed ZeRO-3 | torchrun 多节点 | `rtlcodingagent/train/swift_sft.sh`、`rtlcodingagent/train/configs/zero3.json` |
| 推理 | vLLM | TP / PP / DP，MoE 开 EP；单机 `mp`、多节点 `ray` | `rtlcodingagent/serve/launch_vllm.sh`、`rtlcodingagent/serve/launch_teacher.sh` |

## 预设 GPU 集群与负载落点

`deploy/infra-baseline.yaml` 规定了统一的 8 台物理机基线（256 vCPU / 1 TiB CPU 池 + 16× H100 训练池 + 16× H100 推理池），`deploy/ray/cluster.yaml` 按节点标签将 KubeRay 池映射到对应物理池：

| 物理节点池 | 服务器数 | 单台规格 | 总资源 | 网络与存储 |
|---|---|---|---|---|
| `cpu-pool` | 4 | 64 vCPU / 256 GiB / 0 GPU | 256 vCPU / 1 TiB | 25GbE；2 TB NVMe |
| `gpu-train-pool` | 2 | 96 vCPU / 800 GiB / 8× H100-80G | 192 vCPU / 1.6 TiB / 16× H100 | 200G+ IB/RoCE + NVLink；>= 20 TB 共享存储 |
| `gpu-serve-pool` | 2 | 64 vCPU / 512 GiB / 8× H100-80G | 128 vCPU / 1 TiB / 16× H100 | 25GbE+；共享只读模型权重盘 |

| 池 | Kubernetes 落点 | 单节点 CPU / 内存 | GPU | 副本 |
|---|---|---|---|---|
| head | CPU 节点组 | 8 CPU / 32 GiB | 无 | 1 |
| cpu-workers | CPU 节点组，Ray Data 漏斗 | 16 CPU / 64 GiB | 无 | 4（min 2，max 16） |
| gpu-workers | GPU 节点组，verl actor / ref / rollout | 96 CPU / 800 GiB | 8x H100-80G（`nvidia.com/gpu`） | 2（min 0，max 8，64 GPU 上限） |

| 负载 | 运行时 | 落点 | GPU 分配 | 扩缩规则 |
|---|---|---|---|---|
| 数据漏斗 | Ray Data `map_batches` | cpu-workers | 无 GPU | 按 Ray Data 队列长度自动扩缩 |
| SFT / RFT | verl FSDP | gpu-workers，整节点分配 | Flash 2 节点 = 16 H100 | 按节点整组申请 8 GPU |
| RL / OPD | verl Megatron + vLLM rollout | gpu-workers | Flash 2 节点 = 16 H100；Pro 8 节点 = 64 H100 | 整节点分配；教师独立 |
| 推理服务 | vLLM 学生 / 教师 | 推理 GPU 节点组 | 学生 16 GPU；教师 4 GPU | 与训练隔离 |
| 验证沙盒 | Docker `rtlcodingagent/sim` | Compose 或 Kubernetes CPU 池 | 无 GPU，单副本 4 CPU / 8 GiB | HTTP 扇出；默认 4，示例 8 副本 |
| 遥测 | OTel / Prometheus / Grafana | Kubernetes CPU 服务 | 无 GPU | 固定小规模 |

Docker 镜像与 Kubernetes 资源请求遵循同一划分：数据与沙盒 Pod 只申请 CPU 与内存，
固定在 CPU 节点组；训练与推理 Pod 申请 `nvidia.com/gpu`，固定在 GPU 节点组。
`SANDBOX_URLS` 让 trainer 或漏斗指向 CPU 沙盒池，沙盒副本扩展不消耗 GPU 配额。
训练任务不与沙盒或遥测共享 GPU。

## 集群拉起

Kubernetes（KubeRay）：

```bash
make cluster-up                       # kubectl apply -f deploy/ray/cluster.yaml
kubectl -n rtlcodingagent get raycluster   # head + cpu/gpu worker 组
export RAY_ADDRESS=http://<head-svc>:8265
```

裸机 / 虚拟机：

```bash
RAY_ROLE=head bash deploy/ray/node.sh                          # head 节点
RAY_ROLE=worker RAY_HEAD_IP=10.0.0.1 bash deploy/ray/node.sh   # 每个 worker
```

把任意入口作为 Ray job 提交（driver 在 head，worker 分布全集群）：

```bash
make data-ray        # ray job submit ... python -m rtlcodingagent.data.ray_data_funnel
make ray-grpo        # ray job submit ... python -m verl.trainer.main_ppo --config rtlcodingagent/train/configs/grpo.yaml
```

沙盒池（验证是吞吐瓶颈，独立扩缩）：

```bash
make sandbox-build
SANDBOX_REPLICAS=8 make sandbox-up
export SANDBOX_URLS=http://localhost:8080,http://localhost:8081,...,http://localhost:8087
```

## 规模估算

- **漏斗吞吐** = min(教师 API 吞吐, 验证吞吐)。验证：每样本付 2 次仿真；p95 仿真墙钟 `t`、
  `R` 副本 x 每副本 `C` 在途请求，吞吐 ≈ `R*C/t` 样本/秒。例：`t=30s`、`R=4`、`C=4` →
  0.53 样本/秒 → 1e5 样本约 52 小时；`R=16` → 约 13 小时。先扩副本，再扩 Ray worker。
- **RL 单步**：batch 64 prompt x G=8 = 512 条轨迹；每条以双仿真（开 PPA 则加综合/STA）收尾。
  step 时间通常由沙盒池决定，而不是 GPU；把 `R*C` 配到验证能在 rollout 窗口内完成，否则
  异步 DAPO 的 staleness 会增长。
- **GPU 线**：Flash 2 节点 x 8 H100（FSDP + rollout TP2/EP）；Pro 8 节点 x 8 H100
  （Megatron TP4 x PP2 x EP8）。教师：独立 8-16 H100 vLLM endpoint 或 API。
- **Ray object store**：漏斗 batch 很小（文本行）；若出现 spill，提高 `object_store_memory`
  或降低 `RAY_CONCURRENCY_*` 的 batch 压力，而不是加 worker。

## 故障模式与缓解

| 症状 | 原因 | 缓解 |
|---|---|---|
| 漏斗卡在 dedup | `DedupIndex` actor 是单一共享视图 | 语料 > 1e7 时按 MinHash band 前缀分片索引；精确哈希去重可改 Ray `groupby` |
| NCCL 超时 / 挂起 | 跨节点网络或落后 rank | `NCCL_ASYNC_ERROR_HANDLING=1`、检查 IB/RoCE、降 micro-batch、verl checkpoint 续跑 |
| vLLM KV-cache OOM | `max_model_len` x 并发过大 | 降 `MAX_MODEL_LEN`、`GPU_MEMORY_UTILIZATION`，或加 TP |
| 仿真超时激增 | 长尾 RTL / 池子太小 | 单任务 timeout + batch deadline（沙盒已有）、扩副本、`SandboxTimeoutRate` 告警 |
| 分歧率激增 | reward-hacking 或 TB 语义漂移 | `DualSimDisagreement` 告警；隔离 TB 重验（`docs/eda-semantic-delta.zh.md`） |
| 组内 advantage 全零 | 难任务全组同阶段失败 | 递进 reward 保留部分分（`docs/reward-design.zh.md`）；DAPO `filter_groups` 重采 |
| head 节点丢失 | GCS 单点 | KubeRay GCS 容错 / 重启；job 从 checkpoint 重提 |
| 教师 logprob 错位 | chat-template/tokenizer 漂移 | 花 RL 算力前先跑 OPD 审计（`make opd-audit`） |

## 刻意不做分布式的部分

- 单候选 PPA：一个容器 job（yosys + STA）；并行发生在候选之间（池子），不在单次综合内部。
- 漏斗计数存储：DuckDB 单写者在 driver（`rtlcodingagent/data/funnel_counters.py`）；worker 经 `Stats` actor 上报。
- eval reporter：单进程消费共享 endpoint；pass@k 采样并发是请求级，不另起集群。

verl / vLLM 的精确并行键在 kickoff 时按安装版本钉死（与 `rtlcodingagent/train/configs/opd.yaml` 同一约定）；
上面的拓扑与规模估算与版本无关。

## 公开参考：MiMo-V2.6 RL 基础设施

公开的 MiMo-V2.6 报告（[arXiv:2610.11959](https://arxiv.org/abs/2610.11959)）描述了我们
所用架构家族的大规模一端：

- **规模化异步 RL**：每 step 1,568 条样本、2.7–3.7B tokens，上下文至 1M；控制面/数据面
  解耦，多框架 rollout。我们的 Ray + verl + vLLM 划分在小几个数量级的规模上镜像同一解耦
  （rollout 池 vs trainer vs sandbox 池）；上面的规模表是我们的预算，不反映对方的规模。
- **统一轨迹表示**：跨 rollout 框架单一 schema。我们的 rollout 记录无论由哪个仿真器或
  教师产生都携带相同字段，因此漏斗计数与坏例挖掘可以直接比较。
- **训推一致性**：报告把 rollout 与 trainer 之间的 logprob 漂移当作一等故障模式。我们的
  对应物是 OPD 审计（`make opd-audit`）加 kickoff 版本钉死。

我们将其作为拓扑的公开先行工作引用；所有配置均不假设他们的规模。