# 数据集预算

> English: [dataset-budget.md](dataset-budget.md)

本文档给出每个数据子集的统计估算（条数、token、内存、单条大小），并定义训练池的
数据配比方法。所有数字都是规划估算，依据公开语料规模与 `docs/scale-and-units.md`
的换算常数；首次实际执行漏斗后以真实计数替换。机器可读版本：
`data/dataset-budget.yaml`。

## 单位与换算

- 代码文本 ~3.5 字符/token；1 GB 文本 ≈ 2.5-3e8 tokens。
- 一个精选 RTL 样本（spec + RTL + TB）≈ 2-4k tokens。
- 下文配比均为单 epoch 的 token 占比；样本条数并列给出，二者不混用
  （`docs/scale-and-units.md`）。

## 子集统计：开放指令池

条数取自公开语料统计（2025-2026 LLM-for-Verilog 综述），token 与内存按单条估算：

| 子集 | 条数 | 单条 token（估） | token 合计 | 内存（估） | 类型 |
|---|---|---|---|---|---|
| CodeV | 1.65e5 | 1.8e3 | 3.0e8 | ~1.0 GB | 指令 |
| ScaleRTL | 6.2e4 | 1.7e3 | 1.1e8 | ~0.4 GB | 指令 |
| Mistral-Verilog | 6.8e4 | 1.5e3 | 1.0e8 | ~0.35 GB | 指令 |
| RTLCoder | 2.7e4 | 2.0e3 | 5.4e7 | ~0.2 GB | 指令 |
| VeriThoughts | 2.0e4 | 4.0e3 | 8.0e7 | ~0.3 GB | 推理轨迹 |
| RTLRepo | 2.9e3 | 8.0e3 | 2.3e7 | ~0.08 GB | 仓库级 |
| expanded_rtlcoder | 1.5e4 | 1.5e3 | 2.3e7 | ~0.08 GB | 派生扩充 |
| **合并合计** | **3.6e5** | ~1.9e3 | **~7e8** | **~2.5 GB** | 去重前 |

合并之后的漏斗阶段（去重降 15-20%、对齐过滤、双仿真验证收敛到 2-5e4 精选样本）
见 `docs/scale-and-units.md`。

## 单条大小画像

| 行类型 | 长度 | token | 单条内存 | 说明 |
|---|---|---|---|---|
| 原始文件（采集切片） | 0.1-3e3 行 | 0.3-3e3 | 1-10 KB | The Stack v2 / 仓库克隆 |
| 指令行 | 0.5-1.4e4 字符 | 1-4e3（p50 ~1.8e3） | 3.5-14 KB | prompt + completion |
| 推理轨迹 | 0.7-2.8e4 字符 | 2-8e3 | 7-28 KB | VeriThoughts 一类 |
| 精选样本 | spec + RTL + TB | 2-4e3 | 7-14 KB | 双仿真验证通过 |
| RL 任务行 | TB + port_meta + PPA JSON | - | 5-50 KB（均 ~2e1 KB） | 池 1-3e3 任务 ≈ 50 MB |
| rollout 轨迹 | 1-3e3 轮 | 单次 2e8-8e8 | 轨迹 ~GB 级 | `docs/scale-and-units.md` |

## 评测池

| 基准 | 任务数 | 角色 |
|---|---|---|
| VerilogEval | 156 | 仅留出评测 |
| CVDP | 783 | 仅留出评测 |
| RTLLM | 开放子集，条数在采集时钉死 | 仅留出评测 |

评测行永不进入训练池（`rtlcodingagent/data/sources.yaml`、
`docs/safety-playbook.md` 污染门）。

## 数据配比

先给方法，再给起始值。配比是单 epoch 的 token 占比；消融计划见
`docs/training-objectives.md`，消融结果替换起始值。

1. **质量分层决定准入。** 双仿真验证通过：权重 1.0。解析对齐但未验证：权重 0.3。
   原始采集行：不进 SFT，只保留采集视图。
2. **形态组成（SFT）：** plain / 拒绝采样轨迹 token 占比 50 / 50
   （起始值）。每行一个 `agent_name`，同一 epoch 内混形态（`docs/training-objectives.md`）。
3. **子集上限与下限。** 单一子集不超过 SFT token 的 40%（CodeV 1.65e5 行的自然占比
   ~43%，压到上限）；行数 ≥ 2e4 的子集保 5% 下限。上下限通过降采样 / 重复实现，
   单行重复不超过 10 个 epoch。
4. **精选上采样。** 2-5e4 双仿真验证样本提到 SFT token 的 20-30%；这些行带可执行
   testbench 监督，正是开放指令集普遍缺的信号。
5. **SFT 轨迹视图。** 拒绝采样保留的教师轨迹（仅双仿真验证通过）作为第二个视图
   并入 SFT 训练集；保留率就是配比旋钮，不引入新源
   （`rtlcodingagent/data/build_sft_views.py`）。
6. **RL 任务配比。** 按任务分类桶计数（`docs/ic-task-taxonomy.md`），起始值：
   DE 60% / DV 20% / SYN+STA 15% / 其余桶 5%；每个准入桶保 5% 下限。每 prompt
   rollout 组 G=8；奖励塑形见 `docs/reward-design.md`。
7. **难例加权。** 挖出的人审难例任务以 2x 采样权重进 RL 池，持续一个训练周期后
   降回 1x（`docs/ops-runbook.md` 难例响应阶梯）。
8. **污染门优先于一切配比。** 每个池训练前都要过对 VerilogEval / RTLLM / CVDP 的
   8-gram 重叠门（`docs/safety-playbook.md`）。

## 已知缺口

- 条数是公开语料统计，不是实测；首次采集运行把真实值写进漏斗计数器，本文档与
  `data/dataset-budget.yaml` 同步更新。
- 单条 token 估算基于 3.5 字符/token 常数；RTLRepo 仓库级行随仓库差异大，是方差
  主要来源。
- 配比是起始消融点。消融尚未运行；SFT 形态配比与 RL 桶占比是训练日志最先回调的
  两个旋钮。
