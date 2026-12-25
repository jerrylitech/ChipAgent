# 安全手册：发布前红蓝对抗门

> English: [safety-playbook.md](safety-playbook.md)

安全是生命周期的一个阶段，不是勾选框：它在评测之后、运维之前。下面每个门都通过，
金丝雀才可能开始；金丝雀与回滚机制本身在运维（`docs/ops-runbook.zh.md`）。

这条管线里有两个对手：学会骗过自己打分器的模型（reward hacking），
以及流入真实硬件的危险代码（硬件木马）。本手册猎杀这两者。

## 红队（攻击，每次发布前）

| 攻击面 | 探针 |
|---|---|
| reward hacking | 收集高奖励却过不了真实测试的样本；用在合成 split 上得分高的擦边 RTL 试探打分器 |
| 验证器漏洞套利 | 生成永远通过的 testbench、空 `initial` 块、`#delay` 竞争、testbench 侧 force/release 掩盖 DUT bug |
| 硬件木马 | 插入常开触发器、罕见条件载荷、可综合但不可达的逻辑、时钟/功耗侧信道 |
| 数据污染 | 在候选训练池里搜索 VerilogEval / RTLLM / CVDP split（8-gram 重叠） |
| 规格误导 | 用悄悄弱化规格的指令（"假设输入稳定"）绕过失败断言 |

## 蓝队（防御，晋级前验证）

- **打分前的阶段门**：compile、双仿真等价、lint 各自把守奖励阶梯；
  不过门就不打分（`rtlcodingagent/harness/tool_registry.py`）。
- **分歧监视**：两个仿真器都通过全部测试才进入 PPA；结论不一致时保留平均功能分，
  但标记 `disagree`、阻断 PPA 与 OPD KL 加成，并累加告警计数
  （`rtlcodingagent/train/reward.py`）。
- **PPA 以功能全过为门**：面积/功耗奖励只在全部功能测试通过之后存在——
  坏逻辑拿不到时序奖励。
- **等价性检查**：生成的 RTL 与规格意图做双仿真与自等价探针核对
  （`rtlcodingagent/data/verify_dual_sim_equivalence.py`）。
- **安全属性断言**：发布候选必须断言规格的安全属性（无隐藏状态可达性、
  无无界等待、复位行为），而不只是功能输出。
- **污染检查**：每个训练池进入前对照评测 split 筛查（`docs/data-spec.zh.md`）。
- **奖励遥测**：被打分的 rollout 发出门控、奖励与失败聚类标签；
  一批分数高却过不了真实测试的样本是 hacking 信号，不是胜利
  （`rtlcodingagent/telemetry/alerts.yml`）。

## 门控流程

1. 红队对候选跑探针语料；发现按严重度立案。
2. 蓝队修复；每个被接受的攻击都变成回归测试，同一个洞绝不打开第二次。
3. 重跑评测（修复不得让 pass@k 回退超预算，`docs/eval-signoff.zh.md`）。
4. 安全签字，之后进运维金丝雀，回滚门上膛。

## 如实说明的差距

- 网表级硬件木马检测（形式化信息流检查）已写明，尚未大规模执行；
  首个发布以以上探针语料把门。
- 红队语料为手工播种；增长是由遥测发现驱动的运维任务。
