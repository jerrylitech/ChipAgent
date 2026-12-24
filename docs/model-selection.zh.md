> English: [model-selection.md](model-selection.md)

# 模型选型

## 双基座线策略

工业后训练在同一数据与 harness 上跑"快速验证线 + 正式生产线"。本仓库用同一开源家族镜像该结构：

| 线 | 基座 | 规格 | 许可证 | 角色 |
|---|---|---|---|---|
| 迭代线 | `XiaomiMiMo/MiMo-V2.6-Flash` | 310B MoE / 15B 激活，1M ctx，混合思考 | MIT | smoke test、配置搜索、reward 消融 |
| 生产线 | `XiaomiMiMo/MiMo-V2.6-Pro` | 1.02T MoE / 42B 激活，1M ctx，omnimodal | MIT | 正式 SFT/RFT/OPD/RL 交付；Flash 线的 OPD 教师 |

理由：agentic 导向家族、原生工具使用与混合思考；MIT 权重使基座及其输出均可合规蒸馏；MoE
激活参数量使 rollout 成本正比于激活而非总参数。HF revision 于 kickoff 时 pin；
`model.path` / `actor_rollout_ref.model.path` 换线不改代码。

## Pro 与 Flash 的关系

同家族兄弟，**并非**官方父子蒸馏血缘：

- 共享 V2.6 主干：混合 SWA/全局注意力（窗口 128、5:1）、无共享专家的稀疏 MoE FFN
  （Flash 256 专家 / 激活 8，Pro 384 / 8）、MTP 式投机解码器、中期训练后 1M 上下文
  （V2.6 技术报告）。
- 各自独立预训练：V2.6-Flash 48T token（26T 文本 + 22T 全模态），V2.6-Pro 30T（27T + 3T）；
  更早的 MiMo-V2-Flash 报告描述其自身 27T、309B/15B 的训练。两者随后并行经历 agent 为中心的
  中期训练与大规模异步 RL。
- 官方能力融合方式是 MOPD / MOPD2：领域专化教师以 token 级 KL reward 监督学生 on-policy
  rollout。官方对外蒸馏的例子是 `MiMo-V2.6-Distill-Qwen-9B`（在 77.4B MiMo 生成 token 上
  SFT，其中 27.2B 为 loss token）。
- 因此我们的 Pro -> Flash 自蒸馏是主动的后训练选择，而非对官方血缘的断言：离线视图
  （spec/TB/TIR/CoT）加在线 OPD（`docs/training-objectives.zh.md`）。双方权重均 MIT，合规干净。

## 教师 tiers（构造上即蒸馏合规）

| Tier | 模型 | 许可证 | 用途 |
|---|---|---|---|
| 家族旗舰 | `MiMo-V2.6-Pro` | MIT | Pro -> Flash 自蒸馏：离线 spec/TB/TIR 视图**与**在线 OPD 教师（`rtlcodingagent/train/on_policy_distillation.py`） |
| 跨家族代码 frontier | `Qwen/Qwen3-Coder-480B-A35B-Instruct` | Apache-2.0 | spec 反向、TB 正向、TIR 教师 |
| 跨家族推理 frontier | `deepseek-ai/DeepSeek-R1-0528` | MIT | CoT-IFT 推理轨迹 |
| 推理备选 | `Qwen/Qwen3-235B-A22B-Thinking-2507` | Apache-2.0 | CoT 消融 |
| 闭源 frontier（GPT-5.x / Claude Opus 4.x / Gemini 3 Pro） | API 条款 | **默认不允许蒸馏** | 仅作 eval judge / spec critic；或**仅在签署企业蒸馏协议后**作训练数据教师 |

闭源 API 条款普遍禁止用输出训练竞争模型，故默认排除出训练数据生成；用它作教师的公司均签有
协议。上表开源 frontier 为商业级且许可证干净，因此是默认教师。

## 思考模式

- MiMo V2 家族支持混合思考（Flash 有文档）：rollout 可开关思考。因此 CoT-IFT 蒸馏的是**领域
  推理深度与轨迹质量**而非能力本身；thinking-on/off rollout 消融分离其贡献。
- smoke profile 基座（Qwen2.5-Coder-7B-Instruct）无思考模式；该 profile 下 CoT-IFT 注入能力。
  Qwen3-Coder / Qwen3-Coder-Next 仅非思考，故只作代码/TIR 教师，不作 CoT 教师。

## Profiles

- **production profile（默认）**：上述基座与教师；集群假设见下。
- **smoke profile（可选真跑）**：`MODEL=Qwen/Qwen2.5-Coder-7B-Instruct`、
  `TEACHER_MODEL=Qwen/Qwen2.5-Coder-32B-Instruct`、`COT_TEACHER_MODEL=Qwen/Qwen3-32B`
  （开 `enable_thinking`）；单节点友好，仅用于 CPU/GPU smoke 验证。

## 集群与预算假设（纸面方案，不执行）

- Flash 线：16x H100-80G（2 节点）FSDP/EP rollout+训练；教师各 8x H100 vLLM 或 API。
- Pro 线：64x H100-80G（8 节点）Megatron EP/TP/PP；RL 2-3 轮、每轮约 2-4k H100 小时。
- OPD：教师独立服务（Pro 约 16x H100，或 MXFP4 下 8x H100）；每轮约 1-2k H100 小时。
- rollout 预算 1e8-1e9 token（见 `docs/scale-and-units.zh.md`）；验证成本由递进 reward 与
  (code hash, constraints) 缓存约束。

## 检查点与模型管理

每次完成的训练或优化任务登记一条检查点记录：检查点 id、基座模型、阶段、优化器步数、
数据版本、评测门禁结果、产物路径与 SHA-256 摘要、状态。看板状态为 `superseded`、
`kept`、`promoted`、`canary`。晋升要求 eval gate 优于记录基线，并通过
`docs/eval-signoff.zh.md` 的开源流程 signoff 代理；`canary` 在切片上运行到流量门通过。
注册表保留当前晋升检查点与历史晋升检查点，用于一步回滚（`docs/ops-runbook.zh.md`）。

模型管理是一张表，每个检查点一行：状态、基座与许可、用途、训练数据版本、评测证据、
局限、安全门、产物摘要、负责人 / 状态。smoke 检查点标注仅验证接线，不是质量门。
行内记录实际跑了哪些检查：开源流程代理包括 Verilator lint、OpenSTA、coverage 与
双仿真一致性；不声称商业 DRC/LVS/ERC 或 golden STA。看板模型栏用这张模型管理表
呈现检查点注册表，不再拆成卡片布局。

## 消融开关

- 基座规模/线：Flash <-> Pro，经配置 path。
- 思考基座消融：Flash 上 thinking-on vs thinking-off rollout。
- TIR 教师升级/备选：`Kimi-K2-Instruct`（Modified MIT），经 `TEACHER_MODEL`。
- CoT 教师备选：Qwen3-235B-A22B-Thinking-2507，经 `COT_TEACHER_MODEL`。
- OPD 开关与教师更换：`make train-opd` vs `make train-grpo`；`OPD_TEACHER_MODEL`
  Pro <-> Qwen3-Coder-480B；投入算力前先 `make opd-audit` 测 KL 差距。
- smoke profile 用于廉价真实验证（见上）。
- RL 期间冻结 MoE router：MiMo-V2.6 报告（[arXiv:2610.11959](https://arxiv.org/abs/2610.11959)）
  报告的训练稳定器；候选消融，尚未成为配置旋钮。

选型由 eval gate 复核：任何基座或教师更换必须重跑 `make eval` 并优于记录基线方可晋升。