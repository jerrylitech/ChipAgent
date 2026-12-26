# RTL Coding Agent

[![CI](https://github.com/jerrylitech/RTLCodingAgent/actions/workflows/ci.yml/badge.svg)](https://github.com/jerrylitech/RTLCodingAgent/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)

[English](README.md) | 中文

**[Coding Agent](https://github.com/jerrylitech/CodingAgent) 的派生子项目：面向 RTL（Verilog / SystemVerilog）代码模型的开放八阶段生命周期。**

RTL Coding Agent 把开放 RTL 语料变成经过验证的代码模型。生命周期每一阶段都在本仓库提供脚本、
配置、双语设计文档与验收条件，运维以 telemetry 为本。

数据 -> 模型 -> 训练 -> 推理 -> Harness -> 评测 -> 安全 -> 运维

| 阶段 | 模块 | 技术栈 |
|---|---|---|
| 数据 | `rtlcodingagent/data/` | HF datasets, git, DuckDB + Parquet, MinHash, slang/verible, 双仿真验证；Ray Data 分布式漏斗 |
| 模型 | `docs/model-selection.zh.md` | MiMo-V2.6-Flash（迭代线）/ MiMo-V2.6-Pro（生产线），MIT 开源权重 |
| 训练 | `rtlcodingagent/train/` | XiaomiMiMo/verl（Ray + FSDP 多节点，Pro 线 Megatron TP/PP/EP）, SFT 训练集, 拒绝采样, 在线蒸馏（OPD）, GRPO / DAPO, 递进稠密 reward（语法 -> 功能 -> PPA） |
| 推理 | `rtlcodingagent/serve/` | vLLM OpenAI-compatible 服务（TP / PP / DP + 专家并行，mp 或 ray executor），rollout / 评测 / 消费者共用 |
| Harness | `rtlcodingagent/harness/`, `rtlcodingagent/sandbox/` | 多 harness 注册表（我们的 loop、mimoagent、pi、mini-swe-agent），同一种 EpisodeTrace，Docker EDA 沙盒 (Icarus + Verilator + cocotb + Yosys + OpenSTA) |
| 评测 | `rtlcodingagent/eval/` | VerilogEval, RTLLM, CVDP（开源 split），pass@k reporter 带失败归因 |
| 安全 | `docs/safety-playbook.zh.md` | 发布前红蓝对抗门：reward hacking、验证器漏洞、硬件木马、污染检查；分层门，每个攻击都变成回归测试 |
| 运维 | `rtlcodingagent/telemetry/`, `rtlcodingagent/dashboard/` | OpenTelemetry, Prometheus, Grafana, trace store, 带标注 / 反馈 / SMOKE 标签的八阶段 smoke dashboard, 本地反馈采集器, 数据/评测看板, 发布门 |

## 快速开始

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make sandbox-build     # 构建 EDA 沙盒镜像
SANDBOX_REPLICAS=4 make sandbox-up   # 验证副本池
make telemetry-up      # collector + prometheus + pushgateway + grafana
make serve             # vLLM 端点 :8000（TENSOR_PARALLEL_SIZE / ENABLE_EXPERT_PARALLEL）
make data              # 单机漏斗：ingest -> ... -> split -> 蒸馏视图
make cluster-up        # KubeRay 集群（或在每台 VM 上跑 deploy/ray/node.sh）
make data-ray          # Ray Data 分布式漏斗
make train-sft         # verl SFT 用 SFT 训练集（plain + 拒绝采样轨迹）；多节点用 make ray-sft
make serve-teacher     # OPD 教师端点 :8001
make opd-audit         # 师生 KL 差距审计：判断 OPD 是否值得投入算力
make train-opd         # 在线蒸馏：稠密教师 KL + 递进结果 reward
make train-grpo        # verl GRPO 可验证奖励（2 节点）；train-grpo-pro：Megatron 8 节点
make eval              # pass@k 套件 + reporter + 回归门
make dashboard         # Streamlit 看板：数据漏斗、评测榜、坏例
make smoke             # CPU smoke episode + 带标注 / 反馈标签的八阶段 dashboard（golden 档）
make smoke-open100     # 用 100 条真实开源 RTL 样本跑离线数据阶段 smoke
make internal-benchmark   # 重新生成冻结的内部 benchmark manifest
SMOKE_WITH_MODEL=1 make smoke   # 可选模型档
make test lint typecheck   # 纯 CPU 检查：lint、类型、单元测试
```

`make test lint typecheck` 与 `make smoke` 可在 CPU 上运行。smoke runner 写出
`artifacts/smoke/dashboard.html`（带 ANNOTATION、FEEDBACK、PEOPLE、SMOKE、DOCS 标签、
示例账号登录、账号切换与按角色限制标签权限的账号菜单、本轮本地遥测与双语子文档的八阶段双语 dashboard）；
FEEDBACK 标签提交到本地反馈采集器
（`python -m rtlcodingagent.harness.user_feedback_collector serve`，
`http://127.0.0.1:8787/feedback`）。已核验且同意的提交导出为数据增强候选。训练与推理
配置为计划产物；CI 只运行 CPU 测试。

带检查点与故障排查的逐步教程见 `docs/tutorial.zh.md` 与项目主页；集群拓扑与容量估算见
`docs/distributed.zh.md`。

以上命令均不需要商业 EDA license。商业工具（VCS / Design Compiler / PrimeTime / UVM 仿真器）
经 `docs/eda-semantic-delta.zh.md` 的适配器契约支持。

## 设计文档

- `docs/engineering-challenges.zh.md` - 逐阶段项目难点与麻烦点、关键设计判断、
  人与AI分工、期望结果与验收条件
- `docs/architecture.zh.md` - 组件、rollout/验证/训练解耦、同步 vs 异步
- `docs/distributed.zh.md` - Ray 集群拓扑、并行轴、容量数学、故障模式
- `docs/tutorial.zh.md` - 完整演练：clone -> 沙盒 -> 数据 -> SFT/OPD/RL -> 评测 -> 运维
- `docs/model-selection.zh.md` - 双线基模、教师分级、蒸馏合法性、Pro/Flash 关系
- `docs/training-objectives.zh.md` - SFT / OPD / RLVR 阶梯、KL 形式化、多 harness RLVR、MiMo 组件栈、消融
- `docs/reward-design.zh.md` - 递进稠密 reward 阶梯、反 hacking、标定
- `docs/data-spec.zh.md` - 样本 schema、端口元数据、PPA 约束、split、SFT 蒸馏视图
- `docs/data-splits.zh.md` - 任务划分清单、难度与模块字段、数据集复用规则
- `docs/scale-and-units.zh.md` - 单位口径与各阶段体量目标
- `docs/dataset-budget.zh.md` - 子集统计估算（条数、token、内存、单条大小）与配比方法
- `docs/eda-semantic-delta.zh.md` - 开源 vs 商业 EDA 语义、适配器契约
- `docs/ops-runbook.zh.md` - telemetry、SLO、留存、坏例挖掘与响应阶梯、反馈采集、上线前检查清单、发布门
- `docs/safety-playbook.zh.md` - 发布前红蓝对抗门、reward-hacking 探针、发布门
- `docs/ic-task-taxonomy.zh.md` - 流程到任务方法与 DE/DV/DFT/SYN/STA/PD/K库/IP 目录
- `docs/context-ontology.zh.md` - 本体、Context pack、Skill 注册表、Tool 契约
- `docs/eval-signoff.zh.md` - coverage instrumentation 与开源流程 signoff 代理门
- `docs/trajectory-schema.zh.md` - 含工程师修正的六段轨迹
- `docs/smoke-test.zh.md` - 本地 smoke episode：计数器种子任务、golden vs 7B rollout 两档、验收条件

每篇文档均有英文版（同名去掉 `.zh`）。

## 参考文献

- Xiaomi LLM-Core Team. "MiMo-V2.6: Scaling Reinforcement Learning Towards
  Self-Improvement." arXiv:2610.11959 (2026)。引用于分组 agentic 评分、多层
  reward-hacking 防御与异步 RL 拓扑（`docs/reward-design.zh.md`、
  `docs/distributed.zh.md`）。
- Xiaomi LLM-Core Team. "MiMo-V2-Flash Technical Report." arXiv:2601.02780 (2026)。
  引用于 MOPD（多教师 on-policy 蒸馏）目标（`docs/training-objectives.zh.md`）。
- [XiaomiMiMo/mimoagent](https://github.com/XiaomiMiMo/mimoagent)。引用于多 harness rollout
  设计：白盒 loop 与黑盒编码 CLI 组合在同一套任务/环境契约上
  （`rtlcodingagent/harness/harness_registry.py`）。
- [XiaomiMiMo/MiMo-V2.6-RL-oss](https://huggingface.co/datasets/XiaomiMiMo/MiMo-V2.6-RL-oss)
  （Apache-2.0）。引用于 RL 行契约（`agent_name`、`reward_model`、`instance_json`）、
  逐实例 Docker 环境与规则式验证器（`docs/data-spec.zh.md`）；数据集本身没有 RTL 任务。

发布前先过红蓝安全手册（`docs/safety-playbook.zh.md`）；金丝雀与回滚门随后落在运维。

## 消费者

第三方编程 Agent 把所服务 endpoint 当作普通客户端消费：

- `consumers/pi-demo/` — [Pi](https://github.com/earendil-works/pi)（MIT）：OpenAI-compatible provider 配置
- `consumers/codex-demo/` — [Codex](https://github.com/openai/codex)（Apache-2.0）：自定义 `model_providers` 配置
- `consumers/claude-code-demo/` — [Claude Code](https://github.com/anthropics/claude-code)：同一 endpoint 上的 Anthropic Messages 路由
- `consumers/mimo-code-demo/` — [MiMo Code](https://github.com/XiaomiMiMo/MiMo-Code)：Custom Provider 配置
- `consumers/deepseek-harness-demo/` — [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)（MIT）：`cordis.patch.yml` 中的自定义 OpenAI-compatible provider

Pi 同时是多 harness RL 中若干可选黑盒 harness 之一
（`rtlcodingagent/harness/harness_registry.py`）；没有组件依赖单一消费者。

## 许可证

MIT——见 [LICENSE](LICENSE)。引用的模型权重各自保留其原有许可证
（见 `docs/model-selection.zh.md`）。
