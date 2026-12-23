> English: [architecture.md](architecture.md)

# 架构

```
                 +----------------+        +-------------------+
  spec pool ---> | rollout worker | -----> | harness (Python)  |
                 | vLLM, OpenAI   |        | tool-call schema  |
                 +----------------+        | agent loop        |
                        ^                  +---------+---------+
                        |                            | 标准化工具返回
                        |                            v
                 +------+-------+        +-------------------+
                 | verl trainer | <----- | sandbox service   |
                 | FSDP GRPO/   | reward | Docker: Icarus,   |
                 | DAPO,SFT,OPD |        | Verilator, cocotb,|
                 +--------------+        | Yosys, OpenSTA    |
                        |                +---------+---------+
                        |                          | spans/metrics/logs
                        v                          v
                 checkpoint registry        OpenTelemetry collector
                        |                          |
                        v                          v
                 eval runner + gate        Prometheus / Grafana / trace store
                                                   |
                                                   v
                                           dashboard (看板) + bad-case 挖掘
```

## 解耦

- rollout、验证、训练是独立进程/主机。训练机不安装 EDA 工具，通过 HTTP 调用沙盒服务：
  既避免仿真器挤占 GPU 节点内存，也让沙盒算力独立于 GPU 算力扩缩。
- 同一个 vLLM endpoint 服务 rollout 采样、评测与外部消费者；trainer 与 rollout 之间的
  权重同步走 verl 原生机制（我们跟的是 MiMo 团队的
  [XiaomiMiMo/verl](https://github.com/XiaomiMiMo/verl) fork）。
- harness 层是注册表（`rtlcodingagent/harness/harness_registry.py`）：白盒 loop（我们自己的、
  mimoagent）与黑盒编码 CLI（pi、mini-swe-agent）是同一个 `EpisodeTrace`、同一份
  tool-call/return 契约（`rtlcodingagent/harness/tool_call_schema.py`）后面的可互换适配器，
  RL 跨 harness 训练，没有任何单一 loop 是不可替代的。
- OPD 增加第二个 vLLM endpoint 服务教师（`OPD_TEACHER_BASE_URL`）：学生 on-policy rollout，
  教师为学生 token 打分，稠密反向 KL reward 与递进结果 reward 合成
  （`docs/training-objectives.zh.md`）。

## 同步与异步 rollout

- 同步（默认）：生成 batch -> 验证 -> 更新。严格 on-policy、稳定；长尾仿真由单任务 timeout
  与 batch 级 deadline 约束。
- 异步（可选，`rtlcodingagent/train/configs/dapo.yaml` 的 rollout mode）：生成与训练流水线化以提高 GPU
  利用率；策略滞后由 max policy lag 约束，配置中注明。
- EDA 墙钟时间从秒级到分钟级；timeout、按 (code hash, constraints) 缓存、递进 reward
  （语法 -> 功能 -> PPA）共同控制验证成本。
- 集群拓扑：数据用 Ray Data，训练用 verl（XiaomiMiMo/verl；Ray + FSDP / Megatron），
  推理用 vLLM（TP/PP/DP + EP），验证用沙盒副本池（`docs/distributed.zh.md`）。

## Trace store

每个 completion 产生一棵 span 树：generate -> compile -> sim -> ppa -> reward。span 经 OTLP
导出并批量落 Parquet（`artifacts/traces/`），可用 SQL 挖掘失败案例并回流数据规则
（见 `docs/ops-runbook.md`）。