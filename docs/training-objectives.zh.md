> English: [training-objectives.md](training-objectives.md)

# 训练目标

## 阶梯：SFT -> OPD -> RLVR

| 阶段 | 数据分布 | 监督信号 | 密度 | 仓库入口 |
|---|---|---|---|---|
| SFT（plain / 拒绝采样轨迹） | 静态教师语料 | 教师文本上的 token 交叉熵 | 稠密但 off-policy | `make train-sft` |
| OPD（在线蒸馏） | **学生自己的 rollout** | 教师 logprobs -> 逐 token 反向 KL reward + 门控结果 reward | 稠密且 on-policy | `make train-opd` |
| RLVR（GRPO / DAPO） | 学生自己的 rollout | 语法 -> 功能 -> PPA 递进 reward | 逐层稠密，每条轨迹一个标量 | `make train-grpo` / `make train-dapo` |

拒绝采样内嵌在 SFT 轨迹视图（`artifacts/sft/trajectories/train.jsonl`）中：每个任务采样 G 次，
仅保留双仿真验证通过的轨迹。它是 SFT 训练集的一部分，没有独立训练阶段或独立 checkpoint。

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
PPA，语法与功能均取两工具平均。`syntax`、`disagree` 阶段只返回纯结果 reward、
**不给 KL 加成**，因此畸形代码与双仿真分歧绝不会被蒸馏项奖励。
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

## 云上 OPD 计划

保留两套云上路线；先试 PyTRIO，阿里云百炼作为后备。两条路线使用同一份已验证 RTL prompt
池，并按同一 held-out 评测门判定。

进度快照：

- 离线数据流：16 条自包含 RTL 任务（10 条单模块、6 条多模块）已走通完整流程。16/16
  通过 Icarus + Verilator 双仿真验证；划分为 13 train / 2 val / 1 test；SFT 训练集 35
  行（13 条 plain + 22 条通过拒绝采样的轨迹）；RL pool 16 行，输出 Parquet 与 ms-swift
  JSONL。
- 本地训练：已在缓存的 `mlx-community/Qwen2.5-Coder-7B-Instruct-4bit` MLX 模型上执行
  一次单步 OPSD smoke；完整的 SFT、OPD 或 RLVR 训练尚未运行。CPU smoke、lint、类型检查
  和单元测试通过。
- 本地 OPSD：`rtlcodingagent/train/opsd_local.py` 用同一个初始模型作为学生和固定特权
  教师。本机为 Apple M5（10 个 CPU 核、10 核集成 Apple GPU、24 GB 统一内存；没有独立
  NVIDIA GPU）。单步 smoke 在任务 `sc-10` 上采样 24 个 completion token，平均反向 KL
  `0.5257`、loss `0.2629`、单步耗时 `0.929 s`、含模型加载总耗时 `81.76 s`、峰值内存
  `5.081 GB`。报告位于 `artifacts/opd/local/opsd_report.json`，LoRA 适配器位于
  `artifacts/opd/local/adapter.safetensors`。
- PyTRIO：`pytrio-skill`、`pytrio==0.2.13` 与 `swanlab==0.10.7` 已安装到 `.venv`；
  工作区认证尚未完成（`trio status` 提示需要 `trio login` 或 `PYTRIO_API_KEY`）。
- 百炼：模板与校验脚本已配置在 `rtlcodingagent/train/configs/bailian_opd.yaml` 和
  `rtlcodingagent/train/bailian_opd.py`；`make bailian-opd-plan` 校验通过。
  `DASHSCOPE_API_KEY` 尚未设置，因此未提交任务。

路线 1：PyTRIO（先试）

1. 用 `trio login` 或 `PYTRIO_API_KEY` 认证，`trio status` 确认工作区，并列出可用教师/学生
   模型；选择 tokenizer 与 chat template 一致的模型对。
2. 复用 `artifacts/rl/train.parquet` 的 prompt 作为 OPD 数据流。val/test 不参与训练，输入
   为 prompt-only，由学生在线采样。
3. 为 `rtlcodingagent/train/on_policy_distillation.py` 增加 PyTRIO 适配器（或新增同目录
   脚本），使用 `trio.ServiceClient()`、学生 `TrainingClient`、学生 sampler 和教师
   `SamplingClient`。
4. 每步：学生采样 completion 并保留 old logprobs；教师对
   `prompt_tokens + completion_tokens` 计算 logprob；只取 completion 区间对齐；计算
   `reverse_kl = student_logprob - teacher_logprob` 与
   `advantage = -kl_penalty_coef * reverse_kl`；用 `loss_fn="importance_sampling"` 训练；
   用 `save_weights_for_sampler()` 保存 sampler 权重。
5. 向 SwanLab 记录 `opd/reverse_kl_mean`、`opd/reverse_kl_std`、completion 长度/token
   吞吐和 trainer 指标。
6. 先在 train split 上跑小规模 smoke。验收：教师与学生 tokenizer 对齐检查通过；reverse
   KL 有限且已记录；sampler 权重保存成功；`make eval` 在 val/test 上记录基线且无回退；
   训练数据不包含 val/test。
7. 回退条件：认证、兼容模型、配额或 OPD API 阻塞 smoke 时，在不改数据集和评测门的前提下
   切到路线 2。

本地 OPSD 说明：

- 本机硬件核对：当前工作区为 Apple M5，10 个 CPU 核、10 核集成 Apple GPU、24 GB 统一
  内存（`sysctl hw.memsize` = 25769803776 字节）。不是 10 张独立 GPU，也没有 NVIDIA 显存。
  7B 4bit 模型可以放入统一内存，因此本地 smoke 使用单模型 OPSD，而不是同时部署学生和
  教师两个服务。
- 目标：学生只根据题目 prompt 采样 completion；教师通过包含 SFT 参考 RTL 的特权 prompt
  对同一批 completion token 打分；计算 `reverse_kl = student_logprob - teacher_logprob`，
  令 `advantage = -kl_coef * reverse_kl`，再用 completion-only 的 importance-sampling
  loss 更新 LoRA。这是 sampled-token 反向 KL，不是全词表 JSD。
- 运行：`make train-opsd-local` 读取 `artifacts/rl/train.parquet` 与
  `artifacts/sft/train.jsonl`，按精确 user 内容配对全部 13 条训练 prompt，并将 smoke
  限制为 1 个任务、1 步、24 个 completion token、4 层 LoRA（rank 8）。dashboard 的
  TRAINING 页签读取该报告；DATA 页签读取本轮本地数据产物，而不是参考规模规划值。
- 范围限制：本地 smoke 验证采样、教师对齐、反向 KL advantage、梯度更新和适配器保存；
  尚未包含 verifier reward、held-out 评测、多步训练或第二个教师 checkpoint。

路线 2：阿里云百炼 OPD（后试）

1. 配置 DashScope 凭据与百炼访问权限；确认同一模型家族、tokenizer 对齐的教师/学生模型。
   教师必须是百炼模型 ID，而非 HuggingFace 权重路径，且强于学生。
2. 用 `make bailian-opd-plan` 解析并校验仓库模板；通过 Python SDK `AgenticRL().run(...)`、
   YAML，或 `make bailian-opd-submit` / `dashscope rl jobs create --config config.yaml`
   提交。设置 `teacher_model` 启用 OPD；`training.type` 选择全参 `pg_opd` 或
   `pg_opd_lora`。模板为纯 Model OPD 保留 `functions: null`，仅在 `pg_opd_lora` 时把
   LoRA 字段放在 `training.hyper_parameters` 下，切换到 `pg_opd` 时移除这些字段。
   `make bailian-opd-submit` 需要 `DASHSCOPE_API_KEY` 和 `dashscope` CLI；密钥只保留在
   本地 shell/.env，不写入解析后的 YAML。
3. 先用同一 prompt 池跑纯 Model OPD（`functions=None`）；如需工具使用监督，再评估用
   Function Compute 自定义 Rollout 和/或 Reward 组件的 Agentic OPD。
4. 记录约束：OPD 模式不消费 `kl_loss_coef`；从保存的 checkpoint 继续训练目前需要客户经理
   开通。
5. 验收与路线 1 对齐：smoke 任务完成、蒸馏指标可见、held-out 评测门运行成功，并在放大前
   与 PyTRIO 比较成本和指标。

选择规则：两条路线保持同一 RL pool、教师/学生家族约束与评测门；选择先完成干净 smoke 且在
同预算内取得可测 held-out 提升的路线。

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

SFT / SFT+OPD / SFT+RL / SFT+OPD+RL，全部在同一数据、harness 与 eval gate 上。SFT 使用
由两视图拼成的训练集；轨迹视图（含其拒绝过滤）的消融通过从训练集中移除该视图完成。
RL 行另做 reward 形状消融：递进稠密阶梯（默认）vs 稀疏二值门控 vs 关 PPA，同数据同预算
（`docs/reward-design.zh.md`）。
晋升规则不变：任何目标或教师更换必须重跑 `make eval` 并优于记录基线（`rtlcodingagent/eval/pass_at_k_reporter.py`）。