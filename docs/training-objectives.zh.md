> English: [training-objectives.md](training-objectives.md)

# 训练目标

## 阶梯：SFT -> RFT -> OPD -> RLVR

| 阶段 | 数据分布 | 监督信号 | 密度 | 仓库入口 |
|---|---|---|---|---|
| SFT（plain / CoT-IFT / TIR-IFT） | 静态教师语料 | 教师文本上的 token 交叉熵 | 稠密但 off-policy | `make train-sft` |
| RFT（拒绝采样微调） | 静态、经仿真验证的教师样本 | 保留样本上的交叉熵 | 稠密但 off-policy | `make train-rft` |
| OPD（在线蒸馏） | **学生自己的 rollout** | 教师 logprobs -> 逐 token 反向 KL reward + 门控结果 reward | 稠密且 on-policy | `make train-opd` |
| RLVR（GRPO / DAPO） | 学生自己的 rollout | 语法 -> 功能 -> PPA 递进 reward | 逐层稠密，每条轨迹一个标量 | `make train-grpo` / `make train-dapo` |

OPD 位于 SFT 与 RL 之间的原因：

- SFT 受限于静态教师分布：学生在推理时真正到达的状态从未获得监督（exposure bias / 覆盖上限）。
- RLVR 的结果 reward 仍是每条轨迹一个标量：即使有递进阶梯（`docs/reward-design.zh.md`），
  在数千 RTL token 上做信用分配噪声大、收敛慢。
- OPD 在**学生自己的分布上**给出稠密 token 级监督，单位 token 的能力迁移更快，并在融合多个
  领域教师时缓解跷跷板效应（一项能力上升、另一项回退）。

公开先例：MiMo-V2-Flash 的后训练范式即 Multi-Teacher On-Policy Distillation（MOPD，
[arXiv 2601.02780](https://arxiv.org/abs/2601.02780) §4.1/§4.4）：通用 SFT -> 领域专化教师
（RL/SFT）-> 学生 on-policy rollout，由教师的 token 级 KL reward **加**可验证结果 reward 共同
监督。MiMo-V2.6 进一步扩展为带前缀条件 rollout 的 MOPD2。反向 KL 在线蒸馏亦即 Thinking
Machines 的表述；GKD（Agarwal et al., 2023）是教师同机全 logits 的变体。

## 形式化

对 prompt x 与学生 rollout y ~ pi_S：

```
r_t     = logp_T(y_t | x, y_<t) - logp_S(y_t | x, y_<t)     # 反向 KL 的单样本估计
R       = w_out * R_gated(y) + w_kl * mean_t(r_t)           # OPD_W_OUT=1.0, OPD_W_KL=0.5
```

`R_gated` 即递进稠密 reward（`rtlcodingagent/train/reward.py`、`docs/reward-design.zh.md`）：语法 -> 功能 ->
PPA，逐层连续部分分。`parse`、`elab`、`compile`、`disagree` 阶段只返回纯结果 reward、
**不给 KL 加成**，因此畸形代码与双仿真分歧（reward-hacking 信号）绝不会被蒸馏项奖励。
`rtlcodingagent/train/configs/opd.yaml` 中 `kl_coef` 为 0：reward 内的教师 KL
取代参考模型 KL 惩罚。

## 多 harness RLVR

RL rollout 不绑定单一 agent harness。每条 RL 行携带 `agent_name`（
[MiMo-V2.6-RL-oss](https://huggingface.co/datasets/XiaomiMiMo/MiMo-V2.6-RL-oss) 行契约），
`rtlcodingagent/harness/harness_registry.py` 把 episode 派发到对应 harness 的适配器。
每个适配器返回同一种 `EpisodeTrace`，所以一个 reward、一个 trainer 读所有轨迹：

| `agent_name` | 类别 | 运行什么 |
|---|---|---|
| `rtlcodingagent` | 白盒 | 我们的 tool-call loop（`rtlcodingagent/harness/agent_loop.py`） |
| `mimoagent` | 白盒 | [mimoagent](https://github.com/XiaomiMiMo/mimoagent) 默认 agent loop，跑同一套任务/环境契约 |
| `pi` | 黑盒 | Pi 上游 CLI 装进任务沙盒；我们出题、给仓库打分 |
| `mini-swe-agent` | 黑盒 | mini-swe-agent 上游 CLI 装进沙盒（mimoagent 的上游） |

为什么跨 harness 训练：只在一个 loop 上调出来的策略会过拟合那个 loop 的工具节奏、
prompt 框架与错误风格。harness 混合（每行一个 `agent_name`，同 batch 内混排）与
mimoagent 的多配置分配——多个 `-c` profile 在实例间随机化做 A/B——是同一个鲁棒性思路，
也与开源 RL 数据一致：每行用 `agent_name` 绑定 harness，而不是把某个 harness 写死进任务。
黑盒适配器保持 mimoagent 的分工：上游 CLI 跑在任务环境里，任务与打分归我们。

## MiMo 团队组件

凡是 MiMo 团队为这个阶段开源了组件，RTL Coding Agent 就用它：

| 阶段 | 组件 | 来源 |
|---|---|---|
| 基座 + 教师模型 | MiMo-V2.6-Flash / Pro | `docs/model-selection.zh.md` |
| RL 训练 | verl fork | [github.com/XiaomiMiMo/verl](https://github.com/XiaomiMiMo/verl) |
| rollout 框架 | mimoagent | [github.com/XiaomiMiMo/mimoagent](https://github.com/XiaomiMiMo/mimoagent) |
| RL 任务/环境契约 | MiMo-V2.6-RL-oss | [HF 数据集](https://huggingface.co/datasets/XiaomiMiMo/MiMo-V2.6-RL-oss) |
| 环境镜像 | `xiaomimimo/mimo-v2.6-rl-oss` | [Docker Hub](https://hub.docker.com/r/xiaomimimo/mimo-v2.6-rl-oss) |

范围边界：MiMo-V2.6-RL-oss 没有 RTL 任务——我们借它的行 schema、逐实例 Docker 契约与
验证器纪律，不借它的数据，RTL 镜像带自己的预处理。按所提供的配置保持
`anti_hack_cleanup: true`（数据集 2026-10-19 更新）：开源镜像已内置防作弊预处理，
我们的漏斗与 `docs/safety-playbook.zh.md` 在 RTL 一侧守住等价规则。

## 教师选择

| 教师 | 许可证 | 角色 |
|---|---|---|
| `XiaomiMiMo/MiMo-V2.6-Pro`（默认） | MIT | 家族自蒸馏 Pro -> Flash；通用 + agentic 行为 |
| `Qwen/Qwen3-Coder-480B-A35B-Instruct` | Apache-2.0 | RTL 领域教师；可先在我们验证语料上做领域专化（SFT/RL），对应 MOPD 第二阶段 |
| `deepseek-ai/DeepSeek-R1-0528` | MIT | 面向思考模式轨迹的 CoT 推理教师 |
| 闭源 frontier | API 条款 | 默认排除出训练监督（见 `docs/model-selection.zh.md`） |

Pro 与 Flash 是同家族兄弟而非官方父子蒸馏血缘（见 `docs/model-selection.zh.md`）；Pro -> Flash
自蒸馏是我们的后训练选择，权重与输出在 MIT 下均合规。

## 服务模式

1. **远程教师 logprobs（默认，生产线）**：教师独立 vLLM endpoint（`OPD_TEACHER_BASE_URL`，
   `:8001`）；`prompt_logprobs=0` 返回每个实际 prompt token 的 logprob，教师无需生成即可为
   学生续接打分。kickoff 时 pin 的注意事项：学生 rollout 与教师打分 prompt 之间的
   chat-template/tokenizer 对齐；top-k 截断意味着这是采样式反向 KL 估计，而非全词表精确 KL。
2. **同机全 logits GKD（smoke profile）**：教师与学生可同机时（如 Qwen2.5-Coder-32B 教师 /
   7B 学生），用全词表精确 token 级 KL/JSD（TRL `GKDTrainer` 风格）。无截断、无模板失配。

多轮扩展（MOPD2 风格，规划中）：对 TIR 轨迹，每个 assistant 轮次边界给出一个历史前缀；学生
从该前缀重新生成一轮，由教师打分。这恰好在结果 reward 最难设计之处（长工具使用链）提供稠密
监督。

## 数据、算力、telemetry

- 不需要新语料：OPD 复用 RL pool prompts（`artifacts/rl/*.parquet`，1-3k 任务）。学生在线
  生成，教师只打分。
- 教师服务：Pro（42B 激活）约 16x H100，或 MXFP4 下 8x H100；Qwen3-Coder-480B（A35B）约
  8x H100。一轮 OPD 约 1-2k H100 小时；KL 路径不需要仿真器，故单位监督 token 成本低于
  RLVR；结果项仍支付门控验证成本。
- `make opd-audit`（`python -m rtlcodingagent.train.on_policy_distillation`）采样学生 rollout，测量对教师的平均反向 KL，写
  `artifacts/opd/audit.parquet`。差距大 -> 值得跑 OPD；差距小 -> 直接进 RLVR。
- 每条打分 rollout 产生 `opd` span（teacher、mean_reverse_kl、gate、reward）进入 trace
  store；KL 曲线与门通过率与其他 reward span 一样是看板/Alertmanager 输入
  （`docs/ops-runbook.zh.md`）。

## 消融矩阵

SFT / SFT+RFT / SFT+OPD / SFT+RL / SFT+OPD+RL，全部在同一数据、harness 与 eval gate 上。
RL 行另做 reward 形状消融：递进稠密阶梯（默认）vs 稀疏二值门控 vs 关 PPA，同数据同预算
（`docs/reward-design.zh.md`）。
晋升规则不变：任何目标或教师更换必须重跑 `make eval` 并优于记录基线（`rtlcodingagent/eval/pass_at_k_reporter.py`）。