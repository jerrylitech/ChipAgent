# Coverage 与 signoff 门

仅靠仿真 pass/fail 无法给 RTL 质量排序。本文为 eval gate 补上两个缺失的工程信号：
**coverage** 与开源流程的 **signoff 代理**。

## Coverage instrumentation

- Line + toggle：每次仿真用 Verilator `--coverage`（line、toggle、user）；eval reporter
  契约携带逐模块 coverage 字段，解析器随 coverage instrumentation 修订落地。
- Functional：TB 发出 cocotb covergroup / bin 计数；bin 在任务契约中声明
  （`docs/ic-task-taxonomy.zh.md`），因此 "coverage" 永远指对已声明意图的覆盖，而非对偶然
  代码的覆盖。
- 驱动奖励的是增量而非绝对值：候选必须关闭目标 bin 且不回归其他 bin；eval gate 逐 run
  记录两个数字。

| 门指标 | 阈值（DV 任务） | 来源 |
|---|---|---|
| Line coverage | >= 90% | Verilator |
| Toggle coverage | >= 80% | Verilator |
| 声明的 functional bin | >= 95% 关闭 | cocotb covergroup |
| Coverage 回归 | 相对基线 0 bin 丢失 | eval reporter diff |

## Signoff 代理（开源流程）

商业 signoff（DRC/LVS/ERC、golden STA）无法用开源工具复现；我们不假装可以。开源流程的
代理门为：

1. Lint clean：Verilator `--lint-only` 在约定 waiver 清单下零告警。
2. STA clean：OpenSTA 在钉死 SDC 上 setup/hold slack >= 0。
3. 上表 coverage 阈值达标。
4. 双仿真器（Icarus vs Verilator）在全 TB 套件上一致。
5. `REWARD_USE_PPA` 开启时 PPA 在声明包络内（`docs/reward-design.zh.md`）。

通过代理门的 checkpoint **仅在开源流程内**可晋升；model card 写明实际跑了哪些检查。

## 适配器插槽（暂空）

tool 契约预留 `drc`、`lvs`、`atpg`、`spice` 插槽，带类型化契约与 adapter-missing 反馈
（`docs/context-ontology.zh.md`）；`rtlcodingagent/sandbox/server.py` 今天只实现开源 sim/syn/sta 路径。
商业或缺失开源适配器（PD 用 OpenROAD、K库 用 ngspice）插在那里；在此之前这些任务在分类
学中保持 `roadmap`，标准可评审但不可执行。

## 自动失败分析与修补路径

失败分析采用 AutoFA 模式。每条失败 rollout 在评估前先过预检作弊检查；被标记的
rollout 单独计数且不进入训练。评估器在最早未恢复步骤为每条失败 rollout 标注
唯一失败模式，并把结果归因到模型、harness 或 grader。每条标注携带证据回执：
`trace`、`verifier`、`artifacts`、`raw_outcome` 逐项标记 included / absent；
缺失证据按 absent 记录、不猜测，证据不足时评估器以 `outcome_cause_unavailable`
弃权。

修补建议把每类故障映射到 `docs/ops-runbook.zh.md` 的增量阶梯：第 1 级 harness /
verifier / 数据规则修补，不训练；第 2 级增量 SFT；第 3 级 on-policy 蒸馏（OPD）；
第 4 级 RLVR GRPO / DAPO。未归因的失败不进入训练。

失败检测器只有同时满足以下条件才可晋升：覆盖超过 1% 的失败、`ppv_at_pi0` >= 70%、
已完成复核中评估器遵循率 >= 90%、来自至少 5 个不同源任务；同一任务的重复 rollout
只计一次。看板评测栏把自动失败分析（指标、带证据回执与修补路径的失败模式）和
失败检测器质量与 pass@k 趋势分开呈现。

## 门流水线

`make eval` → coverage + signoff 代理 → 回归切片 → 发布门（`docs/ops-runbook.zh.md`）。
coverage 与 signoff 结果是轨迹的一段，坏例挖掘因此能把"仿真通过但丢 bin"与功能失败分开
聚类。