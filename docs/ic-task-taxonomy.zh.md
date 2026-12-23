# IC 任务分类学

工程流程不是任务。本文定义 RTL Coding Agent 如何把真实芯片设计流程切分为 **IC Task**：可定义、
可执行、可评估、带显式正确性标准的单元。任务只有在正确性标准可被沙箱机器校验
（`docs/eval-signoff.zh.md`）后才进入 RL 池。

## 从流程到任务

1. **挖掘流程**：读流程日志、issue 跟踪与回归报告；按 频率 × 工程师工时 × 可验证性 排序。
2. **切片**：一个任务 = 一份输入契约、一个输出产物、一条正确性标准。正确性需人工判断的
   步骤不进 RL 池（改作人工量表评测行）。
3. **定义标准**：沙箱可执行的检查（仿真通过、coverage 增量、STA clean、lint clean、协议
   检查）。没有标准，就没有任务。
4. **准入**：标准在三个历史案例上复现、在一个已知坏例上失败后，任务才进入
   `rtlcodingagent/data/sources.yaml`。
5. **捕获**：每次执行写完整轨迹（`docs/trajectory-schema.zh.md`），含工程师修正，使任务
   定义本身也能被证据修订。

## 任务目录

状态：`live` = 今天即可在开源沙箱运行；`ready` = 契约已定义、沙箱适配器存在但尚未入 RL
池；`roadmap` = 需要商业或缺失的开源适配器，诚实标注未实现。

| 方向 | 任务 | 输入 → 输出 | 正确性标准 | 状态 |
|---|---|---|---|---|
| DE | rtl-gen | spec → RTL | 双仿真通过 + lint clean | live |
| DE | rtl-repair | bug 报告 + RTL → 补丁 | 失败测试转通过且无回归 | live |
| DV | tb-gen | RTL → cocotb/UVM 风格 TB | 自等价 + coverage 增量 > 0 | live |
| DV | cov-close | coverage 空洞 → 定向测试 | 目标 bin 关闭且无 coverage 回归 | ready |
| DFT | scan-insert | netlist → 扫描链 | ATPG 图形仿真通过、链完整性 | roadmap |
| SYN | syn-recipe | 约束 → 综合脚本 | 时序/面积达基线（`yosys`） | live |
| STA | sta-fix | 违例报告 → ECO | OpenSTA setup/hold clean | live |
| PD | place-route | netlist → 布局布线 DB | 经 OpenROAD 适配器 DRC/LVS clean | roadmap |
| K库 | char-lib | cell netlist → liberty | lib 时序与 SPICE 相关性在容差内 | roadmap |
| IP | ip-integ | IP spec → wrapper + 测试 | 接口协议检查通过 | ready |

## 诚实的缺口

- DFT/PD/K库 需要 ATPG、布局布线与 SPICE 特征化适配器；tool 契约预留适配器插槽但沙箱
  一个都不附带。标准先写出来，契约在花算力之前就可评审。
- `cov-close` 与 `ip-integ` 是 `ready` 而非 `live`：准入前提是 `docs/eval-signoff.zh.md`
  的 coverage  instrumentation 先落进 eval gate。
- 目录刻意窄于完整 CAD 平台：项目管理与 license 编排是集成契约
  （`docs/ops-runbook.zh.md`），不是任务。