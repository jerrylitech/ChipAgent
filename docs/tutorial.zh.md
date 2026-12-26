# 教程

本指南按顺序走完整个生命周期。每一步给出命令、产物、以及进入下一步前的检查点。全程支持
两种硬件 profile：

| Profile | 硬件 | 用途 |
|---|---|---|
| smoke | 单节点 1-8 卡（24 GB+）、Docker | 开发、调试、小语料、单机脚本 |
| production | Flash：2 节点 x 8 H100-80G；Pro：8 节点 x 8 H100-80G；Ray 集群 + 沙盒池 | 正式训练 |

全程不需要商业 EDA license。

## 0. 前置条件

- Python 3.12+、Docker（compose v2）、git。
- 仅生产需要：Kubernetes + KubeRay，或一组免密 SSH 的虚拟机与共享文件系统（NFS/Lustre）
  存放 `artifacts/`。
- PPA 的 liberty 文件：把 `nangate45/typical.lib`（可选 sky130）放到 `rtlcodingagent/sandbox/pdk/`，见
  `rtlcodingagent/sandbox/pdk/README.md`。缺文件时 `/ppa` 不可用；reward 阶梯仍可在 `REWARD_USE_PPA=0`
  下工作。

```bash
git clone https://github.com/jerrylitech/RTLCodingAgent.git && cd RTLCodingAgent
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

检查：`python -c "import ray, verl"` 需另装 verl（`pip install verl`）后才成功，repo 在
kickoff 钉版本。`make test` 跑纯单元测试（reward 阶梯、OPD 数学、schema），不需要 GPU
与网络。

## 1. 沙盒：构建与扩缩

```bash
make sandbox-build                 # rtlcodingagent/sim:0.1
SANDBOX_REPLICAS=4 make sandbox-up # 副本池，宿主端口 8080-8083
curl -s localhost:8080/healthz     # {"ok":true}
```

单机 smoke 替代：`docker run -p 8080:8080 -p 9100:9100 rtlcodingagent/sim:0.1`。

检查：`curl -s localhost:8080/compile -H 'content-type: application/json' -d
'{"sources":{"dut.v":"module dut(input clk, output reg q); always @(posedge clk) q <= 1; endmodule"}}'`
返回 `"ok": true` 且带 `parse_ok/elab_ok` 字段。后续所有阶段都要导出池子地址：

```bash
export SANDBOX_URLS=http://localhost:8080,http://localhost:8081,http://localhost:8082,http://localhost:8083
```

## 2. 先起遥测

```bash
make telemetry-up   # collector:4318、Prometheus:9090、pushgateway:9091、Grafana:3000
```

打开 Grafana（admin/admin），dashboard "rtlcodingagent"。Prometheus targets 应显示 vLLM（服务
起来后）、沙盒副本（9100/9110-9113）、harness exporter、pushgateway。告警在
`rtlcodingagent/telemetry/alerts.yml`：sim p95、超时率、双仿真分歧、rollout 吞吐。

检查：`curl -s localhost:9090/api/v1/targets | jq '.data.activeTargets[].health'`。

## 3. 数据漏斗

Smoke（单机、小切片）：

```bash
make data   # ingest -> normalize -> dedup -> annotate -> align -> verify -> split -> SFT 视图
```

教师端点与密钥写在仓库根目录 `.env`（从 `.env.example` 复制；`make` 目标会自动加载）。
`TEACHER_BASE_URL` 是 OpenAI 兼容的 base URL，需要包含 `/v1`，例如
`http://<teacher-host>:8000/v1`。不经过 `make` 直接运行 `python -m` 时，需要在 shell 中
导出同样的环境变量。`make data-ray` 提交的是远端 job，需要在 Ray 集群一侧设置
`TEACHER_BASE_URL`，或通过 job 的运行时环境传入。默认开启 thinking 模式的教师（DeepSeek）需要设置
`TEACHER_EXTRA_BODY='{"thinking":{"type":"disabled"}}'`，否则推理 token 会耗尽输出预算，`content`
为空。CoT 视图会对自己的教师（`COT_TEACHER_MODEL`）按请求重新开启 thinking。

生产（Ray 集群）：

```bash
make cluster-up                                  # 或在每台 VM 上跑 deploy/ray/node.sh
export RAY_ADDRESS=http://<head>:8265
export TEACHER_BASE_URL=http://<teacher-host>:8000/v1
make data-ray                                    # ray job submit -m rtlcodingagent.data.ray_data_funnel
ray job list --address "$RAY_ADDRESS"            # 观察状态
```

可调项：`RAY_CONCURRENCY_NORMALIZE/DEDUP/ANNOTATE/VERIFY`、`RAY_DATA_IN`。两条路径都写同一
份 `artifacts/verified.jsonl` 契约，随后 `split` 写出共享的 `artifacts/splits/manifest.json`
与 `artifacts/sft/{train,val,test}.jsonl`；`make data` 还会构建蒸馏 SFT 视图
（plain / 拒绝采样轨迹）、拼接 SFT 训练集，并从同一划分构建 `artifacts/rl/*.parquet`。
划分与复用规则见 `docs/data-splits.zh.md`。

检查：`make dashboard` → Data funnel 页显示逐 stage kept/dropped；分歧计数为 0 或有解释。
单位口径见 `docs/scale-and-units.zh.md`。

## 4. 起学生 endpoint

```bash
# smoke：单卡
bash rtlcodingagent/serve/launch_vllm.sh
# 生产 Flash 线：8 卡上 TP2 + 专家并行
TENSOR_PARALLEL_SIZE=2 ENABLE_EXPERT_PARALLEL=1 bash rtlcodingagent/serve/launch_vllm.sh
# 多节点：每节点起 Ray，再用 ray backend
DISTRIBUTED_EXECUTOR_BACKEND=ray TENSOR_PARALLEL_SIZE=16 bash rtlcodingagent/serve/launch_vllm.sh
```

检查：

```bash
curl -s localhost:8000/v1/chat/completions -H 'content-type: application/json' -d '{
  "model":"XiaomiMiMo/MiMo-V2.6-Flash",
  "messages":[{"role":"user","content":"Write a Verilog 2-to-1 mux."}]}'
```

同一 endpoint 服务 rollout、评测与外部消费者（`consumers/`：Pi、Codex、Claude Code、
MiMo Code 与 DeepSeek Harness 演示）。

## 5. SFT

```bash
make train-sft     # verl fsdp_sft_trainer，SFT 训练集
# 多节点：
make ray-sft
```

SFT 训练集由 plain 视图与拒绝采样轨迹视图组成（每任务采样 G 次，双仿真验证，通过次数定
难度）；拒绝采样没有独立训练阶段。产物：`artifacts/ckpt/sft`。Pro 线 SFT 备选：
`NNODES=8 NODE_RANK=0 MASTER_ADDR=<head> bash rtlcodingagent/train/swift_sft.sh`（ms-swift + ZeRO-3）。

检查：logger 里的 loss 曲线；`artifacts/ckpt/*/config.json` 存在；晋升前先跑 50 prompt 的
eval 切片（第 8 步）。

## 6. 在线蒸馏（OPD）

```bash
TENSOR_PARALLEL_SIZE=8 ENABLE_EXPERT_PARALLEL=1 bash rtlcodingagent/serve/launch_teacher.sh   # 端口 8001
export OPD_TEACHER_BASE_URL=http://localhost:8001/v1
make opd-audit     # 64 条 RL pool prompt 上的 KL 差距 -> artifacts/opd/audit.parquet
make train-opd     # 仅当审计显示有意义的差距
```

审计打印 `mean_reverse_kl`；接近零说明教师增益有限，OPD 算力不如投给 RL。训练期间每条
打分 rollout 产生 `opd` span（teacher、mean KL、stage、reward）进入 trace store。

检查：Grafana KL 面板下行；stage 分布从 `syntax` / `disagree` 移向 `sim_pass/ppa`。

## 7. RL：GRPO / DAPO / Pro 线

```bash
make train-grpo      # 同步，Flash 线，2 节点
make train-dapo      # 异步、clip-high、filter_groups、overlong buffer
make train-grpo-pro  # Megatron TP4xPP2xEP8，8 节点
# 或提交到集群：make ray-grpo / ray-dapo / ray-opd
```

Reward：语法 -> 功能 -> PPA 递进阶梯（`docs/reward-design.zh.md`）。旋钮：
`REWARD_USE_PPA`、`REWARD_W_SYN/_FUN/_PPA`。验证成本由层门控与 (code hash, constraints)
缓存约束；沙盒池规模要让双仿真在 rollout 窗口内完成（`docs/distributed.zh.md` 规模估算）。

检查：reward 均值上升且 `disagree` 率 < 1%；组内 advantage 方差非零（这正是阶梯的目的）；
异步 policy lag <= `max_policy_lag`。

## 8. 评测与发布门

```bash
make eval   # VerilogEval / RTLLM / CVDP 开源 split，pass@k reporter
```

reporter 相对 `artifacts/eval/baseline.json` 回退时非零退出。晋升规则：任何基座/教师/目标
更换必须重跑 `make eval` 并优于记录基线。

检查：`artifacts/eval/report.md` 的逐 stage 失败归因；只在刻意晋升后更新 baseline。

## 9. 运维：坏例闭环

```bash
make dashboard   # 漏斗 / eval 排行榜 / 坏例
```

坏例 = `gate NOT IN ('sim_pass','ppa')` 的 trace，按 stage 与来源聚类。每个聚类成为一个
issue（repro、trace id、stage、假设）；被接受的 issue 加数据规则与回归测试，然后重跑漏斗
与 eval gate。这就是从生产行为回流数据与训练配置的闭环（`docs/ops-runbook.zh.md`）。

## 10. 生产 checklist

- [ ] liberty 文件就位；在一个已知正确设计上 smoke 过 `/ppa`。
- [ ] `artifacts/` 在共享存储；checkpoint 目录对所有 rank 可写。
- [ ] 教师 API key / endpoint 秘密经 env 注入，绝不提交。
- [ ] 告警已路由（Alertmanager）；SLO 已评审（`docs/ops-runbook.zh.md`）。
- [ ] 回滚：保留上一 checkpoint 与上一 baseline.json；发布门阻断回退。
- [ ] Ray head GCS 容错开启（KubeRay），或 head 重启 runbook 已写明。

## 故障排查

| 症状 | 先查 | 修复 |
|---|---|---|
| `/compile` 总失败 | sources 混入 python TB？ | server 按扩展名过滤 HDL；你的适配器也要同样做 |
| sim p95 告警 | 池子规模 vs 语料长尾 | 扩副本；单任务 timeout 已约束落后者 |
| 分歧告警 | TB 语义漂移或 hacking | 隔离 TB、双仿真重验、查 trace |
| reward 卡在 0.0 或 0.1 | 一个或两个语法工具失败 | 修语法；两个工具都通过才进入 L1 |
| advantage 全零 | 全组同阶段失败 | 阶梯给部分分；仍为零说明任务太难——DAPO filter_groups |
| vLLM 启动 OOM | `MAX_MODEL_LEN` x 并发 | 降 len/utilization，加 TP |
| NCCL 挂起 | 网络 / 落后 rank | `NCCL_ASYNC_ERROR_HANDLING=1`，从 checkpoint 续跑 |
| Ray object store spill | batch 压力 | 提高 object_store_memory，降并发 |
| OPD KL ~ 0 | 教师已与学生一致 | 跳过 OPD，算力投 RL |
| `/ppa` area = 0 | liberty 缺失或综合失败 | 读 `/ppa` log；liberty 放 `rtlcodingagent/sandbox/pdk/` |