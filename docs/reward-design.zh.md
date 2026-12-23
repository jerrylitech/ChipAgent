# 奖励设计：逐层递进的稠密验证 reward

`rtlcodingagent/train/reward.py` 用三层阶梯给每条 rollout 打分——**语法 -> 功能 -> PPA**——每一层都以上一层
通过为门控，但在样本到达的最深层内给出*连续的部分分*。旧的 binary/sign/linear 模式分类已
移除：只有一个有原则的 reward，加消融旋钮。

## 为什么递进，而不是单个门控标量

硬门控（编译失败 = -1、仿真失败 = -0.5）下，难任务上 G=8 的 GRPO 组经常 8 条样本落在同一个
门控值：组内方差为零、advantage 为零、梯度为零。数千 RTL token 的信用分配只能依赖少数恰好
跨门的组。递进阶梯让每个能力水平都保有组内方差：两条坏样本也会因"走得多远、还剩几个错误"
而不同，组内仍能产生可用的 advantage 排序。

## 阶梯

| 层 | 信号来源 | 分数 | stage 标签 |
|---|---|---|---|
| L0 语法 | iverilog 解析/编译 + `verilator --lint-only` elaboration | 里程碑 0.25 / 0.5 / 0.75 / 1.0，失败阶段内按 `1/(1+errors)`  shaping | `parse`、`elab`、`compile`、`syntax` |
| L1 功能 | 双仿真（Icarus 4-state + Verilator 2-state，同一 cocotb TB），逐测试通过率 | `S_fun = (frac_icarus + frac_verilator)/2`；判定分歧强制 `S_fun = 0` | `disagree`、`sim_partial`、`sim_pass` |
| L2 PPA | Yosys + OpenSTA，相对目标值 | `S_ppa = mean(timing, area, power)`；timing 在 WNS >= 0 时为 1，否则 `clip(1+WNS/clock)`；area/power 为 `clip(target/value)` | `ppa` |

```
R = w_syn * S_syn + w_fun * S_fun + w_ppa * S_ppa      # R 属于 [0, 1]
默认: w_syn=0.2, w_fun=0.5, w_ppa=0.3                  # REWARD_W_SYN / _FUN / _PPA
REWARD_USE_PPA=0: w_ppa=0，R 封顶 0.7（不做重归一化；GRPO 在每个 prompt 组内
归一化 advantage，绝对量纲不影响训练）
```

层门控：L1 仅在 `S_syn == 1` 时运行；L2 仅在 `sim_pass`（且开启 PPA）时运行。默认权重下的
示例值：

| 样本 | stage | R |
|---|---|---|
| 2 个语法错误，无法解析 | `parse` | 0.017 |
| 可解析，3 个 elaboration 错误 | `elab` | 0.063 |
| 可 elaborate，1 个编译错误 | `compile` | 0.125 |
| 可编译，双仿真判定分歧 | `disagree` | 0.200 |
| 双仿真均过 3/4 测试 | `sim_partial` | 0.575 |
| 全过，PPA 关 | `sim_pass` | 0.700 |
| 全过，PPA 分 0.967 | `ppa` | 0.990 |

## 反 reward-hacking 保证

- **分歧绝不拿到语法层以上的分**：`disagree` 把 R 封顶在 `w_syn`（0.2），低于任何哪怕只过
  一个测试的样本。同时递增 `reward_dual_sim_disagree_total` 并推送 pushgateway；
  Alertmanager 提 ticket，运维 SLO 要求分歧率 < 1%（`docs/ops-runbook.zh.md`）。
- **PPA 不能拿正确性换面积**：综合/STA 只在功能全过后运行，更小但错误的设计到不了 L2。
- **lint 干净的垃圾刷不到分**：整个语法层封顶 0.2。
- 结果按 `(sha256(code), 权重, ppa 约束, TB 前缀)` 缓存；缓存判定直接复用，不会用不同权重
  重算。

## 验证成本

L0 是两次便宜的编译（秒级）。L1（双仿真）只给语法干净的样本；L2（yosys + STA，分钟级）只给
功能正确的样本。单条 rollout 的期望成本由 L1 主导，缓存命中免费——与之前相同的成本约束
性质，但信号更稠密。

## 遥测与坏例挖掘

每条打分 rollout 产生 `reward` span，携带 `s_syn`、`s_fun`、`s_ppa`、`use_ppa` 与 stage 标签。
看板坏例页聚类所有 `gate NOT IN ('sim_pass','ppa')` 的样本；Grafana 展示逐 stage 通过率与
reward 均值/方差。

## 消融与标定

- 旋钮：`REWARD_W_SYN`、`REWARD_W_FUN`、`REWARD_W_PPA`、`REWARD_USE_PPA`。稀疏二值门控基线
  保留为消融行（`docs/training-objectives.zh.md`），不再是一种模式。
- 诚实的缺口：`1/(1+errors)` shaping 与默认 PPA 目标（1000 um2、10 mW）是启发式。正式 RL
  前在 val split 上标定：reward 必须与 pass@k、PPA 质量单调同序；调整权重/目标直到满足。
- 与 OPD 的交互：稠密教师 KL 加成在 `parse`、`elab`、`compile`、`disagree` 阶段被阻断，
  蒸馏绝不为畸形或 hacking 轨迹付费。

## 公开参考：MiMo-V2.6 RL 报告

公开的 MiMo-V2.6 报告（[arXiv:2610.11959](https://arxiv.org/abs/2610.11959)，
"Scaling Reinforcement Learning Towards Self-Improvement"）记录了我们与之对齐的奖励实践，
只是规模小得多：

- **分组 agentic 评分。** MiMo 对 agentic 轨迹按组评分，而非单一标量裁判。我们的逐测试
  双仿真器部分分是同一思想在 RTL 域的落地：reward 按验证单元分解，全组在不同阶段失败时
  仍能产生可用的 advantage 信号。
- **多层 reward-hacking 防御。** 报告叠加多层防御而非信任单一门控。我们的层次：stage 门
  （`parse`/`elab`/`compile`）、双仿真器分歧封顶（0.2）、PPA 仅在 `sim_pass` 计入、OPD
  加成在畸形阶段被阻断。
- **RL 期间冻结 MoE router。** 报告将其列为训练稳定器。是我们 MoE 基座的候选消融
  （`docs/model-selection.zh.md`），尚未成为配置旋钮。

开源环境数据集
（[XiaomiMiMo/MiMo-V2.6-RL-oss](https://huggingface.co/datasets/XiaomiMiMo/MiMo-V2.6-RL-oss)，
Apache-2.0）钉住了 `artifacts/rl/*.parquet` 遵循的行契约：规则式验证器
（`reward_model.style: rule`）、`extra_info.instance_json` 里的逐实例 Docker 镜像，
以及开源镜像内置的防作弊预处理——按所提供的配置保持 `anti_hack_cleanup: true`。
我们的三层阶梯就是同一套规则验证器纪律的 RTL 实例；该数据集本身没有 RTL 任务
（见 `docs/data-spec.zh.md`）。

刻意保留的差异：PPA 关闭时不做 reward 重归一（原始权重，封顶 0.7）；不做异步 1M 上下文
规模——我们的规模估算见 `docs/distributed.zh.md`。