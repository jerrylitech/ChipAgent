> English: [eda-semantic-delta.md](eda-semantic-delta.md)

# 开源与商业 EDA 的语义差异，及适配器契约

流水线全开源运行。商业工具是同一 HTTP 契约（`rtlcodingagent/sandbox/server.py`）后的可选适配器，绝非依赖。

| 能力 | 开源实现 | 商业对应 | 需记录的语义差异 |
|---|---|---|---|
| 编译 / lint | Icarus v13, Verilator 5.038, slang/verible | VCS | Verilator 为 2-state 周期级：无 X/Z 传播、无延迟语义；Icarus 为 4-state 事件驱动 |
| 功能仿真 | cocotb 2.0.1 on Icarus / Verilator | VCS + UVM | cocotb 测试是 Python 协程；UVM sequence/phase 需商业仿真器执行 |
| 综合 / 面积 | Yosys 0.40 + liberty | Design Compiler | 面积来自 liberty 单位；Yosys 映射与 DC 不同；面积报相对值而非绝对值 |
| 时序 | OpenSTA | PrimeTime | 同 liberty + SDC 下的 WNS/TNS；STA corner 与 derate 不同 |
| 功耗 | OpenSTA `read_saif` / VCD activity | PrimeTime PX | activity 标注模式（SAIF / VCD / 静态默认）必须随每个分数记录 |
| 测试平台生成 | RTL2UVM（生成轨）+ cocotb 编写 | UVM 编写 | RTL2UVM 产出 UVM；UVM 执行需商业适配器，故开源执行走 cocotb |

## 适配器契约

任何仿真/综合后端实现三个端点、请求/响应 schema 完全一致：`/compile`、`/sim`、`/ppa`。
响应携带 `simulator`、`version`、`semantic_mode`（4-state/2-state、activity 模式），
故 incompatible 语义之间的分数绝不互比。

## Reward-hacking 缓解

- 功能 reward 取 Icarus 与 Verilator 的通过率均值；结论不一致时标记为 `disagree` 并阻断 PPA，
  但仍保留平均功能分。
- PPA reward 门控在两个仿真器都通过全部测试之后，并按 (code hash, constraints) 缓存，故综合/STA
  成本对每个唯一候选只付一次。
- 每个 reward 分量连同其 semantic mode 一起记录；reporter 按 stage（syntax / disagree /
  sim_partial / sim_pass / ppa）归因失败，而非单一标量。