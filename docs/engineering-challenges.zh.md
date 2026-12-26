# 工程难点

> English: [engineering-challenges.md](engineering-challenges.md)

本仓库定义面向 RTL / IC 设计 Agent 的开放生命周期：把开放 RTL 语料与
开放 EDA 流程变成芯片设计 Agent——进来是规格，出去是可综合 RTL 与
已验证的 testbench，并附带 PPA 与 signoff 式证据。覆盖重心是 DE / DV 加
开放流程上的 SYN / STA；DFT、PD、K库、IP定制任务以明确就绪状态入目录。

本文档按生命周期阶段（data -> model -> training -> inference -> harness ->
eval -> safety -> ops）逐段记录五件事：项目难点与麻烦点、针对它们的关键
设计判断、人与AI分工、期望结果与验收条件、相关文档与代码。文中阈值是首次
运行必须对照上报的契约，不是已经拿到的结果。

## 1 / DATA - 每个标签都很贵的漏斗

### 项目难点与麻烦点

- **公开语料小而窄。** 公开 RTL 数据集是百到千量级、风格高度重叠；模块
  族扎堆（算术、FSM、总线、存储），基准套件还兼着评测——任何泄漏都会
  虚高 pass@k 并悄悄杀死模型的真正价值。
- **标注消耗算力预算。** 正确性要仿真；PPA 要综合 + STA；等价性
  要第二个仿真器。一个「便宜」却号称已验证的样本，要么没验证，要么是假的。
- **对齐很磨人。** 规格段落、RTL 端口与 testbench 信号必须在名字、位宽、
  语义上一致；一条错误的 port_meta 会同时毒化 SFT 演示与 RL 可验证奖励。
- **难度分布才是真正缺口。** pass@k 在简单任务上饱和；没有难度分层的池子
  只会训出一个「只会做简单题」的模型。多样性（模块族、风格）、准确性
  （验证过 vs 声称）、难度分布、任务覆盖度必须逐发布实测——不能假设。
- **SFT 与 RL 要不同的切片。** SFT 要 plain spec-to-RTL 对加拒绝采样的教师轨迹；
  RL 要带难度梯度的可验证任务池。一个池子两用会饿死其中一个。

### 关键设计判断

- **七段漏斗带计数**：`ingest -> normalize -> deduplicate -> annotate ->
  align_ports -> verify_dual_sim_equivalence -> split`，`funnel_counters.py`
  让每个公布比率都可复算。
- **双仿真等价是数据门。** 样本只有在两个独立仿真器一致时
  才算已验证（`verify_dual_sim_equivalence.py`）；不一致就隔离并累加
  `DISAGREE` 计数。
- **教师生成的标注只是提案。** `annotate.py` 让教师 LLM 起草规格与
  testbench；裁决由确定性仿真器做出。
- **一个归一化池、生成视图**：`build_sft_views.py`（plain 与拒绝采样轨迹视图）、
  `build_sft_train_set.py`（SFT 训练集）、`build_rl_task_pool.py`（RL 契约）
  ——都可追溯到发布，都不手改。
- **TB 可靠性是门，不是抽样过滤**：testbench 只有在参考 RTL 上双仿真一致、
  Verilator branch/toggle 覆盖率与算子变异击杀率达标后才进池（`tb_reliability.py`）。
- **模块范围与经验难度是两个独立字段**：`module_scope` 来自 RTL 模块声明；
  `difficulty` 由模型 pass 率或 reward 分布反推（`task_difficulty.py`），绝不来自
  结构或时序标签。`task_split.py` 固化一份任务级 train/val/test 清单，由 SFT、
  OPD 与 RL 共同复用（`docs/data-splits.zh.md`）。
- **数据价值是逐发布实测的四元组**：多样性（模块族与风格分布）、准确性
  （双仿真验证率）、难度分布（由 rollout 证据得到的经验桶）、任务覆盖度
  （任务类型 x 方向矩阵，来自任务分类学）。

### 人与AI分工

- **人负责**：语料准入与许可（`rtlcodingagent/data/sources.yaml`）、任务分类学
  切片、难度细则签字。
- **自动化负责**：漏斗各阶段、去重、双仿真验证与计数；教师 LLM 提议标注，
  确定性工具拍板。

### 期望结果与验收条件

- 任何训练池零基准污染（训练前污染门）；每行可追溯到发布版本。
- 逐阶段 kept/dropped 计数可复算每个公布比率（`docs/scale-and-units.zh.md`
  口径）。
- SFT 行经双仿真验证后才准入；RL 行带可验证正确性标准；四元组（多样性 /
  准确性 / 难度 / 覆盖度）逐发布上报。
- SFT / RL 视图均为生成，绝不手改。

### 相关文档与代码

`docs/data-spec.zh.md`、`docs/scale-and-units.zh.md`、`docs/ic-task-taxonomy.zh.md`；
`rtlcodingagent/data/`（漏斗各阶段、`build_sft_views.py`、`build_rl_task_pool.py`、
`tb_reliability.py`、`funnel_counters.py`、`sources.yaml`）。

## 2 / MODEL - HDL 语义

### 项目难点与麻烦点

- **代码 LLM 是软件原生的，HDL 流利要靠训练。** 阻塞/非阻塞赋值、时钟
  域、复位语义、时序收敛推理都不是预训练奖励过的东西；一段流利但错的
  Verilog 比笨拙但对的更糟——因为它能编译。
- **thinking 开关是真权衡。** 多步验证推理受益于思考模式；延迟与轨迹
  可读性受损。它必须是消融维度，不能是口味。
- **在线策略蒸馏会继承教师的罪。** 只过一个仿真器却挂另一个的教师轨迹
  绝不能蒸馏；否则学生学会的是那个分歧。

### 关键设计判断

- **钉死的开放基座加消融开关**（`docs/model-selection.zh.md` 的
  MiMo-V2.6-Flash / Pro 策略）：名字、版本、许可证记录在案；thinking 模式
  与规模是一等消融轴。
- **OPD 是带门的阶梯一级：**`on_policy_distillation.py` 只蒸馏
  已验证轨迹；KL 数学有单元测试。
- **工具输入走契约。** 所有进 EDA 工具的模型输出都过
  `tool_call_schema.py`（`ToolCall` / `ToolReturn` / `EpisodeTrace`）；
  模型永远不直接跟 shell 说话。

### 人与AI分工

- **人负责**：基座与许可证决策、消融开关矩阵、规模/单位预算。**AI 负责**：
  生成 RTL、testbench、修复；编译 / 仿真 / STA 的确定性结果裁决真假。

### 期望结果与验收条件

- 每个模型在配置里带名字、版本、许可证、SHA-256。
- OPD 只跑已验证轨迹；KL 与门控行为有单元测试
  （`tests/test_on_policy_distillation.py`）。
- 换基座或开关时对可记录基线的 pass@k 不回归（`gate()` 契约）。

### 相关文档与代码

`docs/model-selection.zh.md`、`docs/scale-and-units.zh.md`；
`rtlcodingagent/train/on_policy_distillation.py`、`rtlcodingagent/harness/tool_call_schema.py`。

## 3 / TRAINING - 可验证但可被刷的奖励

### 项目难点与麻烦点

- **RTL 奖励作弊很具体**：硬编码 testbench 期望输出、对可见 TB 过拟合、
  刷 lint、用功能换 PPA。仿真是地面真值但慢；诱惑是去信代理指标。
- **长工具回合上的信用分配。** 典型回合把 compile -> lint -> sim -> fix
  循环很多次；只给最终分永远说不出是哪一步赚了或丢了任务。
- **没有功能的 PPA 毫无意义。** 算错但更快的电路一文不值；PPA 奖励必须
  门在功能通过之后，否则策略会用正确性买 PPA。
- **分阶段差异化数据。** SFT 取干净的已验证演示与拒绝采样教师轨迹；RLVR 取可验证、
  带经验难度梯度的任务；同一份发布要供出不同的视图与共享划分。

### 关键设计判断

- **渐进式奖励阶梯**：语法（iverilog / verilator-lint 通过均值）-> 功能（双仿真
  通过率均值，结论不一致也取均值）-> PPA（Yosys / OpenSTA，相对目标，门在双仿真
  全部通过之后，带缓存）。分层得分 `R = 0.2 * S_syn + 0.5 * S_fun + 0.3 * S_ppa`，
  权重走 `REWARD_W_*`。
- **分歧是安全绊线：**双仿真结论不一致时保留平均功能分，但标记 `disagree`、阻断
  PPA 与 OPD KL 加成，并累加 `DISAGREE`（`rtlcodingagent/train/reward.py`）；
  分歧率作为奖励作弊警报被监控（目标 < 1%）。
- **训练阶梯**：SFT（含拒绝采样轨迹视图）-> OPD -> RLVR（GRPO / DAPO 配置），
  配预注册消融矩阵，固定数据、harness 与评测门（`docs/training-objectives.zh.md`）。
- **段级过程信用**：tool_feedback 与 engineer_corrections 段承载过程奖励
  的证据；只给结果分不足以教会多步调试回合。

### 人与AI分工

- **人负责**：奖励权重、基线签字、消融矩阵、每个挖掘坏例的验收。
  **AI 负责**：rollout 与候选生成；确定性仿真器与 `gate()` 决定晋升。

### 期望结果与验收条件

- 奖励算术有单元测试：语法双工具均值、双仿真分歧仍取平均且阻断 PPA、PPA 门控、
  缓存行为（`tests/test_reward.py`）。
- 不过 `pass_at_k_reporter.gate()` 对记录基线不回归就不晋升；零回归是
  硬门。
- 双仿真分歧率低于阈值；每条分歧轨迹进坏例看板，不许删掉了事。

### 相关文档与代码

`docs/training-objectives.zh.md`、`docs/reward-design.zh.md`；
`rtlcodingagent/train/reward.py`、`rtlcodingagent/train/configs/`（sft / opd /
grpo / grpo_pro / dapo）、`rtlcodingagent/eval/pass_at_k_reporter.py`。

## 4 / INFERENCE - EDA 墙钟时间占大头

### 项目难点与麻烦点

- **工具延迟占主导。** 编译 / 仿真 / PPA 吃掉墙钟时间；
  rollout 的速度取决于最慢的沙盒调用，而超时会伪装成模型失败。
- **集群与 License 的现实。** rollout 需要算力集群；商业 EDA License（若有）
  会把集群能并行的事串行化；开放流程（Icarus / Verilator / Yosys /
  OpenSTA）必须保持可复现默认。
- **开放与商业 EDA 之间的语义漂移。** 同一段 RTL 在不同工具语义下分数
  可以不同；悄悄混用会毒化所有数字。

### 关键设计判断

- **沙盒是封闭的 HTTP 契约**：`sandbox/server.py` 只暴露 `/compile`、
  `/sim`、`/ppa`；`sta.tcl` 由它自己写自己跑（Tcl 住在工具层，Agent 永远
  不自由 shell）。
- **显式语义模式**：`docs/eda-semantic-delta.zh.md` 定义开放 vs 商业语义
  差与适配器契约（`semantic_mode`），每个分数都记录工具身份。
- **服务拓扑计划优先**：Ray / verl / vLLM rollout-trainer 分离加沙盒池
  （`docs/distributed.zh.md`、`deploy/ray/`）；吞吐目标按
  `docs/scale-and-units.zh.md` 的单位口径计数，不拍脑袋。

### 人与AI分工

- **人负责**：分层/拓扑决策、集群与 License 记账、超时预算。**AI 负责**：
  在契约内发起工具调用；沙盒裁决实际发生了什么。

### 期望结果与验收条件

- 沙盒端点确定性、副作用有界；构造上不可能任意 shell。
- 每个分数记录工具身份 + `semantic_mode`；语义差预期有测试。
- rollout 吞吐与成本按 `docs/scale-and-units.zh.md` 单位上报。

### 相关文档与代码

`docs/distributed.zh.md`、`docs/eda-semantic-delta.zh.md`、
`docs/scale-and-units.zh.md`；`rtlcodingagent/sandbox/`（server / client /
Dockerfile / `Makefile.cocotb` / `pdk/`）、`rtlcodingagent/serve/`、`deploy/ray/`。

## 5 / HARNESS - 把默会工程经验变成契约

### 项目难点与麻烦点

- **默会知识是瓶颈。** DE / DV 工程师「就是知道」的东西——哪些检查重要、
  规格意味着什么、TB 挂了何时该怪 DUT——必须变成显式任务定义：每个任务
  一个输入、一个输出、一个正确性标准，并按高频、高价值、可验证来挑选。
- **上下文是带版本的状态。** 规格、设计阶段、数据版本、流程
  依赖、历史问题随项目变化；必须有上下文架构（ontology / context-pack /
  skill-registry / tool-contract）追踪它们，否则 Agent 在过期真值上推理。
- **轨迹链必须是同一份契约。** 任务 — 上下文 — Agent 操作 — 工具反馈 —
  工程师修正 — 工程结果，模拟回合与真实修正必须同一序列化，否则挖掘与
  训练读的是两个世界。
- **框架更迭不得移动契约。** Agent 循环的时尚会变（自有 loop、mimoagent、
  pi、mini-swe-agent）；回合契约必须在它们之上保持不变。

### 关键设计判断

- **六段轨迹是唯一契约**（`docs/trajectory-schema.zh.md`）：`task`、
  `context_snapshot`、`actions`、`tool_feedback`、`engineer_corrections`、
  `outcome`，代码侧载体是 `EpisodeTrace`
  （`rtlcodingagent/harness/tool_call_schema.py`）。`engineer_corrections` 是
  一等段——跨团队知识进数据，不进聊天记录。
- **IC Task 定义是万物的单位**：`docs/ic-task-taxonomy.zh.md` 里每个任务
  跨 DE / DV / DFT / SYN / STA / PD / K库 / IP 方向都带显式输入 / 输出 /
  正确性标准，各有就绪状态与已知缺口。
- **Context、Ontology、记忆、MCP、Skill 与 Tool**（`docs/context-ontology.zh.md`）：
  ontology 管项目实体（规格、设计阶段、数据版本、流程依赖、历史问题），
  context-pack 管检索，五个记忆存储均带工程师签收规则，MCP 网关提供分 scope
  服务与钉死 schema，skill-registry 包含 `phamcuong21478/rtl-skills`
  （Apache-2.0）的 RTL/EDA 工作流 Skill，tool-contract 管每个可调用项。
- **多 harness 注册表**：`harness_registry.py` 在多个 Agent 循环下跑同一
  契约；`pass_at_k_runner.py` 把 harness 当可测组件对待。
- **平台集成是接线工作。** IC Agent 产品坐在普通工程系统之上：

| 平台 | 接线位置 |
|---|---|
| 项目管理 | 坏例看板 `rtlcodingagent/dashboard/app.py`，轨迹里的问题链接 |
| EDA 流程 | `rtlcodingagent/sandbox/`（`/compile` `/sim` `/ppa）、`Makefile.cocotb` |
| 计算集群 | `deploy/ray/`（cluster.yaml / node.sh / job.sh） |
| License | `sources.yaml` 语料条款、模型许可证、PDK liberty 来源 |
| Git | 发布 tag 钉版（`docs/ops-runbook.zh.md`） |
| 质量检查 | 双仿真等价、覆盖率 + signoff 门 |
| 数据平台 | Parquet 视图、`funnel_counters.py` 比率 |

### 人与AI分工

- **人负责**：定义哪些任务（频率 / 价值 / 可验证性甄选）、ontology 变更、
  沙盒隔离、每条 `engineer_corrections`。**AI 负责**：契约内的规划、工具
  选择与恢复；它的回合是验证候选，不是默认已验证。

### 期望结果与验收条件

- 每个入目录任务都有显式输入 / 输出 / 正确性标准与就绪状态；路线图任务
  如实标注。
- 无论哪个 harness，回合都序列化成六段；修正落进同一 schema 的
  `engineer_corrections`。
- 每个分数都可归因到某个 `context_snapshot`——不在无版本状态上推理。

### 相关文档与代码

`docs/ic-task-taxonomy.zh.md`、`docs/trajectory-schema.zh.md`、
`docs/context-ontology.zh.md`、`docs/architecture.zh.md`；
`rtlcodingagent/harness/`（agent_loop、harness_registry、tool_call_schema、
tool_registry、pass_at_k_runner）。

## 6 / EVAL - 多层正确性

### 项目难点与麻烦点

- **「对」是分层的**：能编译 != 能工作 != 时序收敛。混层的基准分数会藏住
  你真正要看的失败模式；光看 pass@k 会饱和、会泄漏。
- **PPA 是相对工艺节点的。** 绝对面积 / 频率数字跨目标毫无意义；只有带
  缓存的相对目标打分才可比——而缓存失效 bug 看起来就像模型回归。
- **覆盖率是质量标准。** 验证资产的行覆盖 / 翻转覆盖 /
  功能 bin 覆盖是 signoff 工程师先看的东西；交出未测 RTL 的 Agent 比
  拒绝交付的更糟。
- **signoff 没有公开 oracle。** 真 signoff 要商业流程与真 PDK；代理指标
  （lint-clean + STA setup/hold >= 0）必须明确标注为代理。

### 关键设计判断

- **基准适配器评测时新克隆**：经 `benchmark_adapters.py` 接 VerilogEval、
  RTLLM、CVDP（`eval_only`）；训练池永不含基准行（数据阶段的污染门）。
- **三层质量标尺**：`pass@k` 管可比性，覆盖率门管验证质量（行 >= 90%、
  翻转 >= 80%、bin >= 95%、零回归），外加明确标注的 signoff 代理
  （lint-clean + STA setup/hold >= 0），见 `docs/eval-signoff.zh.md`。
- **失败归因与数字同行**：`pass_at_k_reporter.py` 归类失败（语法 / 功能 /
  PPA / 超时），飞轮从结构里挖掘，不凭感觉。
- **`gate()` 就是发布契约**：对记录基线不回归才准晋升；报告格式钉死，
  任何 CPU 复算数字一致。

### 人与AI分工

- **人负责**：基线签字、门阈值、「代理 vs 真 signoff」的解读。**AI 负责**：
  产出尝试与失败证据；绝不自评。

### 期望结果与验收条件

- pass@k 表可从记录的运行复算；每个失败都归桶。
- 覆盖率门在 harness 资产自身上通过；signoff 代理明确且零松弛。
- `gate()` 挡住任何回归变更；零回归强制执行。

### 相关文档与代码

`docs/eval-signoff.zh.md`；`rtlcodingagent/eval/`（benchmark_adapters、
pass_at_k_reporter）、`rtlcodingagent/harness/pass_at_k_runner.py`。

## 7 / SAFETY - 作弊、IP 与来源追溯

### 项目难点与麻烦点

- **奖励作弊按安全攻击对待。** 硬编码 TB 答案、测试过拟合、掩盖分歧，都是
  对训练环完整性的攻击；双仿真分歧率是常设绊线。
- **芯片设计是皇冠明珠。** 即使在开源工厂里，轨迹也可能携带 Agent 之后
  被指向之处的敏感 RTL 或规格；轨迹契约必须让来源可审计。
- **处处要来源。** 语料许可（`sources.yaml`）、模型权重许可、PDK liberty
  文件来源——缺一条记录，下游用户就继承一个法律问题。

### 关键设计判断

- **红蓝门在发布前**（`docs/safety-playbook.zh.md`）：奖励作弊探针、
  分歧率检查、回归回合要求都在发布路径上，不在 wiki 页里。
- **分歧率是常设看门狗**（目标 < 1%）：升高就在毒化奖励之前告警运维。
- **License 编排是契约：**准入的来源与模型连条款记录在案；
  记不了的就不进。

### 人与AI分工

- **人负责**：playbook、License 准入、发布否决权。红队**自动化生成攻击**
  （作弊探针、投毒任务）；确定性门裁决——绝不让模型自评。

### 期望结果与验收条件

- 发布前 playbook 通过；每个被接受的攻击都有对应回归回合。
- 分歧率低于阈值且有告警；公开产物零专有行；每个语料 / 模型 / PDK 文件
  都有来源记录。

### 相关文档与代码

`docs/safety-playbook.zh.md`；`rtlcodingagent/train/reward.py`、
`rtlcodingagent/data/sources.yaml`、`rtlcodingagent/dashboard/app.py`。

## 8 / OPS - 飞轮运营

### 项目难点与麻烦点

- **坏例才是资产。** 挖掘闭环（轨迹 -> Parquet SQL -> 看板 -> 任务池）是
  「追基准的 demo」与「工厂」的分野；没人打理看板，闭环就是装饰。
- **SLO 盯尾部延迟。** 沙盒超时、集群饱和、License 排队都以 p99 的方式
  疼；SLO 必须覆盖工具墙钟时间，不只是 token。
- **可复现是运维功能。** Git 状态与数据平台版本的发布 tag 钉版，是六个月
  前的分数还能复算的前提。

### 关键设计判断

- **telemetry 先行**：逐回合 OTel trace + Prometheus / Grafana 看板
  （`rtlcodingagent/telemetry/`）；分歧率、门状态、工具延迟是一等序列。
- **金丝雀 + 回滚一步到位**：`docs/ops-runbook.zh.md` 定义发布门、错误
  预算与一步回滚；禁 big-bang 发布。
- **挖掘环节人来验收**：挖掘问题要工程师签字（人审）才进 RL 池——自动化聚类，
  人验收。

### 人与AI分工

- **人负责**：on-call、SLO 定义、问题验收、晋升/回滚。**自动化负责**：
  聚类、路由、计数、看板维护。

### 期望结果与验收条件

- 分歧率、门状态、工具延迟有活的看板；告警路由到人。
- 一步回滚演练过；发布 tag 可复算记录分数。
- 每个发布周期至少一条完整闭环痕迹（挖掘坏例 -> 修复 -> 发布）成文。

### 相关文档与代码

`docs/ops-runbook.zh.md`、`docs/tutorial.zh.md`；`rtlcodingagent/telemetry/`、
`rtlcodingagent/dashboard/app.py`、`deploy/`。

## 已知缺口

- 漏斗与奖励体系已定规范并在 CPU 上单测；语料规模运行与真实集群 rollout
  尚未发生——上文所有阈值是首次运行必须对照上报的契约。
- 真 signoff 要商业流程与真 PDK；signoff 代理刻意标注为代理。tapeout、
  封装与测试阶段是任务分类学里的路线图行，不是已就绪声明。
- 日志分析 / 自动调试目前是结构化失败归因加坏例挖掘；还没有专门的自动
  调试 Agent 模块。
- License 编排是记录在案的契约，不承担自动 checkout；数据到模型
  效果的归因建立在同数据消融上，不是因果证明。
